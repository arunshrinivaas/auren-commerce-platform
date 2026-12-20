"""Consent lifecycle, encrypted measurement profile CRUD, and crash-safe key rotation."""

from __future__ import annotations

import math
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.models import ProductConfiguration
from app.commerce.models.privacy import (
    ConsentAuditLog,
    CustomerConsent,
    CustomerMeasurementProfile,
    MeasurementAccessLog,
)
from app.commerce.schemas.privacy import (
    ConsentAuditOut,
    ConsentOut,
    ConsentUpdateIn,
    MeasurementProfileCreateIn,
    MeasurementProfileOut,
    MeasurementProfileUpdateIn,
)
from app.core.encryption import (
    CURRENT_PAYLOAD_VERSION,
    MeasurementKeyRing,
    decrypt_measurements,
    encrypt_measurements,
)

DEFAULT_RETENTION_DAYS = 730


class ConsentRequiredError(PermissionError):
    """Raised when an operation requires an active customer consent."""


class MeasurementNotFoundError(LookupError):
    """Raised when a measurement profile does not exist or is not owned by caller."""


class MeasurementOverwriteGuardError(Exception):
    """Raised when camera-estimated measurements attempt to overwrite confirmed ones."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _validate_measurement_values(measurements: dict[str, float]) -> dict[str, float]:
    """Validate physical centimetre bounds without logging measurement values."""
    cleaned: dict[str, float] = {}
    for key, value in measurements.items():
        if not key or not key.strip():
            raise ValueError("Measurement field key cannot be empty.")
        num = float(value)
        if not math.isfinite(num) or num < 10.0 or num > 300.0:
            raise ValueError(
                f"Measurement '{key}' must be between 10.0 and 300.0 cm."
            )
        cleaned[key.strip()] = round(num, 2)
    return cleaned


async def list_consents(session: AsyncSession, customer_id: str) -> list[ConsentOut]:
    rows = (
        await session.scalars(
            select(CustomerConsent)
            .where(CustomerConsent.customer_id == customer_id)
            .order_by(CustomerConsent.consent_type.asc())
        )
    ).all()
    return [ConsentOut.model_validate(r) for r in rows]


async def list_consent_audit_logs(
    session: AsyncSession, customer_id: str
) -> list[ConsentAuditOut]:
    rows = (
        await session.scalars(
            select(ConsentAuditLog)
            .where(ConsentAuditLog.customer_id == customer_id)
            .order_by(ConsentAuditLog.created_at.desc())
        )
    ).all()
    return [ConsentAuditOut.model_validate(r) for r in rows]


async def update_consent(
    session: AsyncSession,
    *,
    customer_id: str,
    actor_id: str,
    payload: ConsentUpdateIn,
    purge_hook: Any | None = None,
) -> ConsentOut:
    """Atomically grant or revoke consent, purging measurements on MEASUREMENT_STORAGE revocation."""
    now = _utcnow()
    consent = await session.scalar(
        select(CustomerConsent).where(
            CustomerConsent.customer_id == customer_id,
            CustomerConsent.consent_type == payload.consent_type,
        )
    )

    if payload.granted:
        if consent is None:
            consent = CustomerConsent(
                customer_id=customer_id,
                consent_type=payload.consent_type,
                granted=True,
                policy_version=payload.policy_version,
                granted_at=now,
                revoked_at=None,
                updated_at=now,
            )
            session.add(consent)
        else:
            consent.granted = True
            consent.policy_version = payload.policy_version
            consent.granted_at = now
            consent.revoked_at = None
            consent.updated_at = now

        session.add(
            ConsentAuditLog(
                customer_id=customer_id,
                consent_type=payload.consent_type,
                action="GRANTED",
                policy_version=payload.policy_version,
                actor_id=actor_id,
                created_at=now,
            )
        )
    else:
        was_granted = bool(consent and consent.granted)
        if consent is None:
            consent = CustomerConsent(
                customer_id=customer_id,
                consent_type=payload.consent_type,
                granted=False,
                policy_version=payload.policy_version,
                granted_at=None,
                revoked_at=now,
                updated_at=now,
            )
            session.add(consent)
        else:
            consent.granted = False
            consent.policy_version = payload.policy_version
            consent.revoked_at = now
            consent.updated_at = now

        if payload.consent_type == "MEASUREMENT_STORAGE":
            profiles = (
                await session.scalars(
                    select(CustomerMeasurementProfile).where(
                        CustomerMeasurementProfile.customer_id == customer_id,
                        CustomerMeasurementProfile.is_active.is_(True),
                    )
                )
            ).all()
            for profile in profiles:
                profile.encrypted_payload = None
                profile.nonce = None
                profile.is_active = False
                profile.updated_at = now
                session.add(
                    MeasurementAccessLog(
                        profile_id=profile.id,
                        customer_id=customer_id,
                        actor_id=actor_id,
                        actor_role="CUSTOMER",
                        action="PURGE_ON_REVOCATION",
                        reason="Customer revoked MEASUREMENT_STORAGE consent.",
                        created_at=now,
                    )
                )
            if purge_hook is not None:
                purge_hook()
        elif payload.consent_type == "BESPOKE_PRODUCTION":
            from app.commerce.services.manufacturing_service import (
                handle_bespoke_consent_revocation,
            )

            await handle_bespoke_consent_revocation(
                session, customer_id=customer_id, actor_id=actor_id
            )

        session.add(
            ConsentAuditLog(
                customer_id=customer_id,
                consent_type=payload.consent_type,
                action="REVOKED" if was_granted else "REVOKE_IDEMPOTENT",
                policy_version=payload.policy_version,
                actor_id=actor_id,
                created_at=now,
            )
        )

    await session.commit()
    await session.refresh(consent)
    from app.commerce.intelligence.customer_intelligence import invalidate_customer_context

    invalidate_customer_context(customer_id)
    return ConsentOut.model_validate(consent)


async def create_measurement_profile(
    session: AsyncSession,
    *,
    customer_id: str,
    payload: MeasurementProfileCreateIn,
    keyring: MeasurementKeyRing | None = None,
) -> MeasurementProfileOut:
    """Encrypt and store a measurement profile after verifying active MEASUREMENT_STORAGE consent."""
    now = _utcnow()
    consent = await session.scalar(
        select(CustomerConsent).where(
            CustomerConsent.customer_id == customer_id,
            CustomerConsent.consent_type == "MEASUREMENT_STORAGE",
        )
    )
    if consent is None or not consent.granted:
        raise ConsentRequiredError(
            "Active MEASUREMENT_STORAGE consent is required before saving measurements."
        )

    if payload.source == "CAMERA_ESTIMATED":
        cam_consent = await session.scalar(
            select(CustomerConsent).where(
                CustomerConsent.customer_id == customer_id,
                CustomerConsent.consent_type == "CAMERA_PROPORTION_CAPTURE",
            )
        )
        if cam_consent is None or not cam_consent.granted:
            raise ConsentRequiredError(
                "Active CAMERA_PROPORTION_CAPTURE consent is required for camera-estimated measurements."
            )

    cleaned_measurements = _validate_measurement_values(payload.measurements)
    is_validated = payload.source == "CUSTOMER_CONFIRMED"
    confidence = 1.0 if is_validated else float(payload.confidence if payload.confidence is not None else 0.75)
    validated_at = now if is_validated else None
    profile_id = str(uuid.uuid4())
    envelope = encrypt_measurements(
        cleaned_measurements,
        customer_id=customer_id,
        profile_id=profile_id,
        payload_version=CURRENT_PAYLOAD_VERSION,
        keyring=keyring,
    )

    profile = CustomerMeasurementProfile(
        id=profile_id,
        customer_id=customer_id,
        profile_label=payload.profile_label.strip(),
        encrypted_payload=envelope.ciphertext,
        nonce=envelope.nonce,
        key_version=envelope.key_version,
        payload_version=envelope.payload_version,
        source=payload.source,
        is_validated=is_validated,
        confidence=confidence,
        units=payload.units,
        validated_at=validated_at,
        is_active=True,
        last_used_at=now,
        retention_expires_at=now + timedelta(days=DEFAULT_RETENTION_DAYS),
        created_at=now,
        updated_at=now,
    )
    session.add(profile)
    session.add(
        MeasurementAccessLog(
            profile_id=profile.id,
            customer_id=customer_id,
            actor_id=customer_id,
            actor_role="CUSTOMER",
            action="CREATE",
            reason="Customer created measurement profile.",
            created_at=now,
        )
    )
    await session.commit()
    await session.refresh(profile)

    return MeasurementProfileOut(
        id=profile.id,
        profile_label=profile.profile_label,
        measurements=cleaned_measurements,
        key_version=profile.key_version,
        payload_version=profile.payload_version,
        measurement_version=profile.measurement_version,
        source=profile.source,
        is_validated=profile.is_validated,
        confidence=profile.confidence,
        units=profile.units,
        validated_at=profile.validated_at,
        active_configuration_count=0,
        retention_expires_at=profile.retention_expires_at,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


async def update_measurement_profile(
    session: AsyncSession,
    *,
    customer_id: str,
    profile_id: str,
    payload: MeasurementProfileUpdateIn,
    keyring: MeasurementKeyRing | None = None,
) -> MeasurementProfileOut:
    """Update label or re-encrypt measurements, incrementing measurement_version."""
    now = _utcnow()
    consent = await session.scalar(
        select(CustomerConsent).where(
            CustomerConsent.customer_id == customer_id,
            CustomerConsent.consent_type == "MEASUREMENT_STORAGE",
        )
    )
    if consent is None or not consent.granted:
        raise ConsentRequiredError(
            "Active MEASUREMENT_STORAGE consent is required before updating measurements."
        )

    profile = await session.scalar(
        select(CustomerMeasurementProfile).where(
            CustomerMeasurementProfile.id == profile_id,
            CustomerMeasurementProfile.customer_id == customer_id,
            CustomerMeasurementProfile.is_active.is_(True),
        )
    )
    if profile is None or profile.encrypted_payload is None or profile.nonce is None:
        raise MeasurementNotFoundError("Measurement profile not found.")

    if (
        profile.source == "CUSTOMER_CONFIRMED"
        and payload.source == "CAMERA_ESTIMATED"
        and not payload.confirm_overwrite
    ):
        raise MeasurementOverwriteGuardError(
            "Camera-estimated measurements cannot overwrite customer-confirmed measurements without explicit confirmation."
        )

    if payload.source == "CAMERA_ESTIMATED":
        cam_consent = await session.scalar(
            select(CustomerConsent).where(
                CustomerConsent.customer_id == customer_id,
                CustomerConsent.consent_type == "CAMERA_PROPORTION_CAPTURE",
            )
        )
        if cam_consent is None or not cam_consent.granted:
            raise ConsentRequiredError(
                "Active CAMERA_PROPORTION_CAPTURE consent is required for camera-estimated measurements."
            )

    if payload.profile_label is not None:
        profile.profile_label = payload.profile_label.strip()
    if payload.units is not None:
        profile.units = payload.units
    if payload.source is not None:
        profile.source = payload.source
        if payload.source == "CUSTOMER_CONFIRMED":
            profile.is_validated = True
            profile.confidence = 1.0
            profile.validated_at = now
        elif payload.source == "CAMERA_ESTIMATED":
            profile.is_validated = False
            profile.confidence = float(payload.confidence if payload.confidence is not None else 0.75)
            profile.validated_at = None
        else:
            profile.is_validated = False
            profile.confidence = float(payload.confidence if payload.confidence is not None else 0.5)
            profile.validated_at = None

    if payload.measurements is not None:
        cleaned = _validate_measurement_values(payload.measurements)
        envelope = encrypt_measurements(
            cleaned,
            customer_id=customer_id,
            profile_id=profile.id,
            payload_version=CURRENT_PAYLOAD_VERSION,
            keyring=keyring,
        )
        profile.encrypted_payload = envelope.ciphertext
        profile.nonce = envelope.nonce
        profile.key_version = envelope.key_version
        profile.payload_version = envelope.payload_version
        profile.measurement_version += 1
        measurements_out = cleaned
    else:
        measurements_out = decrypt_measurements(
            ciphertext=profile.encrypted_payload,
            nonce=profile.nonce,
            key_version=profile.key_version,
            payload_version=profile.payload_version,
            customer_id=customer_id,
            profile_id=profile.id,
            keyring=keyring,
        )

    profile.updated_at = now
    session.add(
        MeasurementAccessLog(
            profile_id=profile.id,
            customer_id=customer_id,
            actor_id=customer_id,
            actor_role="CUSTOMER",
            action="UPDATE",
            reason="Customer updated measurement profile.",
            created_at=now,
        )
    )
    await session.commit()
    await session.refresh(profile)

    active_count = await session.scalar(
        select(func.count(ProductConfiguration.id)).where(
            ProductConfiguration.measurement_profile_id == profile.id,
            ProductConfiguration.status.in_(("DRAFT", "VALIDATED", "IN_CART")),
        )
    ) or 0

    return MeasurementProfileOut(
        id=profile.id,
        profile_label=profile.profile_label,
        measurements=measurements_out,
        key_version=profile.key_version,
        payload_version=profile.payload_version,
        measurement_version=profile.measurement_version,
        source=profile.source,
        is_validated=profile.is_validated,
        confidence=profile.confidence,
        units=profile.units,
        validated_at=profile.validated_at,
        active_configuration_count=int(active_count),
        retention_expires_at=profile.retention_expires_at,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


async def list_measurement_profiles(
    session: AsyncSession,
    *,
    customer_id: str,
    keyring: MeasurementKeyRing | None = None,
) -> list[MeasurementProfileOut]:
    """Return decrypted active measurement profiles owned by customer_id."""
    rows = (
        await session.scalars(
            select(CustomerMeasurementProfile)
            .where(
                CustomerMeasurementProfile.customer_id == customer_id,
                CustomerMeasurementProfile.is_active.is_(True),
                CustomerMeasurementProfile.encrypted_payload.is_not(None),
            )
            .order_by(CustomerMeasurementProfile.created_at.desc())
        )
    ).all()

    now = _utcnow()
    profile_ids = [r.id for r in rows]
    usage_map: dict[str, int] = {}
    if profile_ids:
        usage_rows = (
            await session.execute(
                select(
                    ProductConfiguration.measurement_profile_id,
                    func.count(ProductConfiguration.id),
                )
                .where(
                    ProductConfiguration.measurement_profile_id.in_(profile_ids),
                    ProductConfiguration.status.in_(("DRAFT", "VALIDATED", "IN_CART")),
                )
                .group_by(ProductConfiguration.measurement_profile_id)
            )
        ).all()
        usage_map = {str(pid): int(cnt) for pid, cnt in usage_rows if pid is not None}

    results: list[MeasurementProfileOut] = []
    for row in rows:
        assert row.encrypted_payload is not None and row.nonce is not None
        measurements = decrypt_measurements(
            ciphertext=row.encrypted_payload,
            nonce=row.nonce,
            key_version=row.key_version,
            payload_version=row.payload_version,
            customer_id=customer_id,
            profile_id=row.id,
            keyring=keyring,
        )
        session.add(
            MeasurementAccessLog(
                profile_id=row.id,
                customer_id=customer_id,
                actor_id=customer_id,
                actor_role="CUSTOMER",
                action="READ",
                reason="Customer listed measurement profiles.",
                created_at=now,
            )
        )
        results.append(
            MeasurementProfileOut(
                id=row.id,
                profile_label=row.profile_label,
                measurements=measurements,
                key_version=row.key_version,
                payload_version=row.payload_version,
                measurement_version=row.measurement_version,
                source=row.source,
                is_validated=row.is_validated,
                confidence=row.confidence,
                units=row.units,
                validated_at=row.validated_at,
                active_configuration_count=usage_map.get(row.id, 0),
                retention_expires_at=row.retention_expires_at,
                created_at=row.created_at,
                updated_at=row.updated_at,
            )
        )

    if rows:
        await session.commit()
    return results


async def delete_measurement_profile(
    session: AsyncSession,
    *,
    customer_id: str,
    profile_id: str,
) -> None:
    """Purge ciphertext and deactivate a measurement profile owned by customer_id."""
    profile = await session.scalar(
        select(CustomerMeasurementProfile).where(
            CustomerMeasurementProfile.id == profile_id,
            CustomerMeasurementProfile.customer_id == customer_id,
            CustomerMeasurementProfile.is_active.is_(True),
        )
    )
    if profile is None:
        raise MeasurementNotFoundError("Measurement profile not found.")

    now = _utcnow()
    profile.encrypted_payload = None
    profile.nonce = None
    profile.is_active = False
    profile.updated_at = now
    session.add(
        MeasurementAccessLog(
            profile_id=profile.id,
            customer_id=customer_id,
            actor_id=customer_id,
            actor_role="CUSTOMER",
            action="DELETE",
            reason="Customer deleted measurement profile.",
            created_at=now,
        )
    )
    await session.commit()


async def rotate_measurement_keys(
    session: AsyncSession,
    *,
    keyring: MeasurementKeyRing | None = None,
    batch_size: int = 50,
    actor_id: str = "SYSTEM_ROTATION",
    fail_after_batches: int | None = None,
) -> dict[str, int]:
    """Resumable, crash-safe batch rotation of encrypted measurement profiles."""
    ring = keyring or MeasurementKeyRing.from_settings()
    target_version = ring.current_version
    rotated = 0
    batches = 0

    while True:
        rows = (
            await session.scalars(
                select(CustomerMeasurementProfile)
                .where(
                    CustomerMeasurementProfile.is_active.is_(True),
                    CustomerMeasurementProfile.encrypted_payload.is_not(None),
                    CustomerMeasurementProfile.key_version < target_version,
                )
                .order_by(CustomerMeasurementProfile.created_at.asc())
                .limit(batch_size)
            )
        ).all()

        if not rows:
            break

        if fail_after_batches is not None and batches >= fail_after_batches:
            raise RuntimeError("Simulated crash during key rotation.")

        now = _utcnow()
        for row in rows:
            assert row.encrypted_payload is not None and row.nonce is not None
            # Authenticate & decrypt using original key_version + original AAD
            measurements = decrypt_measurements(
                ciphertext=row.encrypted_payload,
                nonce=row.nonce,
                key_version=row.key_version,
                payload_version=row.payload_version,
                customer_id=row.customer_id,
                profile_id=row.id,
                keyring=ring,
            )
            # Re-encrypt using new key_version + new AAD + fresh nonce
            new_env = encrypt_measurements(
                measurements,
                customer_id=row.customer_id,
                profile_id=row.id,
                payload_version=row.payload_version,
                keyring=ring,
            )
            old_ver = row.key_version
            row.encrypted_payload = new_env.ciphertext
            row.nonce = new_env.nonce
            row.key_version = new_env.key_version
            row.updated_at = now
            session.add(
                MeasurementAccessLog(
                    profile_id=row.id,
                    customer_id=row.customer_id,
                    actor_id=actor_id,
                    actor_role="ADMIN",
                    action="ROTATE_KEY",
                    reason=f"Rotated key version {old_ver} -> {new_env.key_version}.",
                    created_at=now,
                )
            )
            rotated += 1

        await session.commit()
        batches += 1

    return {"rotated": rotated, "batches": batches, "target_version": target_version}
