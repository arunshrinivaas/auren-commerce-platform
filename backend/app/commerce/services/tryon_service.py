"""AUREN 18.2 3D Virtual Try-On & Garment Visualisation service.

Security & Integrity Guarantees:
- Reuses `customer_measurement_profiles` (AES-256-GCM) and `customer_consents`.
- Never sends raw or decrypted measurements to an LLM or logs them.
- Never invents missing body measurements; missing fields stay null and are explicitly listed.
- Keeps deterministic fit calculation separate from visual 3D proportional shell approximation.
- Reuses `outfit_visualizations` for customer-owned 3D try-on history (no duplicate tables).
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.intelligence.gateway import GatewayNotFoundError, GatewayPermissionError
from app.commerce.intelligence.reconstruction_engine import (
    get_customer_reconstructed_glb_path,
    reconstruct_from_multiview_frames,
)
from app.commerce.models import (
    Customer,
    CustomerConsent,
    CustomerMeasurementProfile,
    CustomerPersonalisationProfileModel,
    OutfitVisualizationModel,
    Product,
)
from app.commerce.schemas.fit import FitRecommendationIn
from app.commerce.schemas.privacy import (
    MeasurementProfileCreateIn,
    MeasurementProfileUpdateIn,
)
from app.commerce.schemas.tryon import (
    AppearanceProfileOut,
    AppearanceUpdateIn,
    BodyMeasurementProvenanceOut,
    BodyModelResponseOut,
    BodyProportionField,
    BodyProportionsOut,
    CameraEstimateIn,
    ConfirmMeasurementsIn,
    MeasurementConfidenceDetailOut,
    ReconstructFromVideoIn,
    GarmentArchetype,
    TryOnColorwayOut,
    TryOnFitZoneOut,
    TryOnSavedItemOut,
    TryOnSaveIn,
    TryOnSessionIn,
    TryOnSessionOut,
    TryOnSizeOptionOut,
    VideoCalibrationIn,
)
from app.commerce.services.fit_service import (
    _infer_product_sizing_profile,
    recommend_fit,
)
from app.commerce.services.privacy_service import (
    ConsentRequiredError,
    MeasurementOverwriteGuardError,
    create_measurement_profile,
    update_measurement_profile,
)
from app.core.config import get_settings
from app.core.encryption import MeasurementKeyRing, decrypt_measurements

BODY_PROPORTION_FIELDS: tuple[BodyProportionField, ...] = (
    "height_cm",
    "shoulder_cm",
    "chest_cm",
    "waist_cm",
    "hip_cm",
    "inseam_cm",
    "arm_length_cm",
)

TRYON_DISCLOSURE = (
    "Proportional 3D body and garment shell visualisation for fit orientation only. "
    "Not a cloth-physics simulation or physical fit guarantee."
)

COLOR_HEX_MAP: dict[str, str] = {
    "charcoal": "#323230",
    "stone": "#D5CFC4",
    "ecru": "#EAE4D7",
    "oxblood": "#5C2228",
    "black": "#171717",
    "navy": "#1E2A3B",
    "olive": "#4E5540",
    "muted grey": "#8B8A86",
    "slate": "#5A6570",
    "camel": "#B79268",
    "espresso": "#3D2B22",
    "indigo": "#24354F",
    "raw rinse": "#1E2B42",
    "ivory": "#F3EFE6",
    "warm white": "#F2EFE9",
    "off white": "#F3EFE6",
    "white": "#F5F3EE",
    "cream": "#EFE9DC",
    "beige": "#D8CCB8",
    "khaki": "#B6A684",
    "brown": "#5C4033",
    "sand": "#CBBBA0",
}


class TryOnError(Exception):
    """Base Virtual Try-On error."""


class TryOnNotFoundError(TryOnError):
    """Raised when product or try-on record is missing."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _color_hex(name: str | None) -> str:
    if not name:
        return "#323230"
    return COLOR_HEX_MAP.get(name.strip().lower(), "#4B4A46")


def _infer_garment_archetype(product: Product) -> tuple[GarmentArchetype, bool, str]:
    dept = (product.department.slug if product.department else "clothing").lower()
    cat = (product.category.slug if product.category else "").lower()
    slug = product.slug.lower()

    if dept == "rituals":
        return (
            "UNSUPPORTED_3D",
            False,
            "Grooming, skincare, and fragrance items do not have wearable 3D garment geometry. Showing product reference.",
        )

    if dept == "footwear":
        if any(k in slug or k in cat for k in ("boot", "chelsea", "chukka")):
            return (
                "FOOTWEAR_BOOT",
                True,
                "Proportional 3D footwear silhouette scaled to foot length. Does not model leather break-in or instep volume.",
            )
        return (
            "FOOTWEAR_LOW",
            True,
            "Proportional 3D low-top footwear silhouette scaled to foot length. Does not model internal last width.",
        )

    if dept == "form" and cat == "underwear":
        if "undershirt" in slug:
            return (
                "UNDERWEAR_TOP",
                True,
                "Proportional base-layer torso shell aligned to chest and waist. Does not simulate jersey stretch.",
            )
        return (
            "UNDERWEAR_BOTTOM",
            True,
            "Proportional base-layer lower shell aligned to waist and hip. Does not simulate elastane recovery.",
        )

    if dept == "accessories":
        if "belt" in slug:
            return (
                "ACCESSORIES_BELT",
                True,
                "Proportional waist-band alignment around the customer waist. Other non-garment accessories use 2D reference.",
            )
        return (
            "UNSUPPORTED_3D",
            False,
            "Non-garment accessories (jewellery, bags, eyewear, leather objects) use 2D editorial reference rather than 3D body draping.",
        )

    if cat == "outerwear":
        return (
            "OUTERWEAR",
            True,
            "Proportional 3D outerwear shell aligned to shoulder, chest, waist, and sleeve proportions. Not a fabric-drape simulation.",
        )
    if cat == "knitwear":
        return (
            "TOPS_KNITWEAR",
            True,
            "Proportional 3D knitwear shell aligned to shoulder, chest, and torso length. Does not simulate knit rib stretch.",
        )
    if cat in ("t-shirts", "tees"):
        return (
            "TOPS_TEE",
            True,
            "Proportional 3D tee shell aligned to shoulder, chest, and torso length. Not a jersey cloth simulation.",
        )
    if cat == "shirts":
        return (
            "TOPS_SHIRT",
            True,
            "Proportional 3D shirt shell aligned to shoulder, chest, waist, and sleeve length. Not a woven-drape simulation.",
        )
    if cat == "denim":
        return (
            "DENIM",
            True,
            "Proportional 3D denim shell aligned to waist, hip, and inseam proportions. Does not simulate raw denim stiffness.",
        )
    if cat == "trousers":
        return (
            "TROUSERS",
            True,
            "Proportional 3D trouser shell aligned to waist, hip, and inseam proportions. Not a pleat-drape simulation.",
        )
    if cat == "accessories" and "belt" in slug:
        return (
            "ACCESSORIES_BELT",
            True,
            "Proportional waist-band alignment around the customer waist.",
        )

    return (
        "UNSUPPORTED_3D",
        False,
        "3D garment geometry is not available for this category. Showing verified 2D product reference.",
    )


async def _active_consents(session: AsyncSession, customer_id: str) -> dict[str, bool]:
    rows = (
        await session.scalars(
            select(CustomerConsent).where(
                CustomerConsent.customer_id == customer_id,
                CustomerConsent.consent_type.in_(
                    ("MEASUREMENT_STORAGE", "CAMERA_PROPORTION_CAPTURE")
                ),
                CustomerConsent.granted.is_(True),
                CustomerConsent.revoked_at.is_(None),
            )
        )
    ).all()
    granted = {r.consent_type for r in rows}
    return {
        "MEASUREMENT_STORAGE": "MEASUREMENT_STORAGE" in granted,
        "CAMERA_PROPORTION_CAPTURE": "CAMERA_PROPORTION_CAPTURE" in granted,
    }


async def _latest_measurement_profile(
    session: AsyncSession, customer_id: str
) -> CustomerMeasurementProfile | None:
    return await session.scalar(
        select(CustomerMeasurementProfile)
        .where(
            CustomerMeasurementProfile.customer_id == customer_id,
            CustomerMeasurementProfile.is_active.is_(True),
        )
        .order_by(CustomerMeasurementProfile.updated_at.desc())
    )


def _decrypt_profile_dict(profile: CustomerMeasurementProfile) -> dict[str, float]:
    keyring = MeasurementKeyRing.from_settings()
    return decrypt_measurements(
        ciphertext=profile.encrypted_payload,
        nonce=profile.nonce,
        customer_id=profile.customer_id,
        profile_id=profile.id,
        key_version=profile.key_version,
        payload_version=profile.payload_version,
        keyring=keyring,
    )


async def get_body_model(
    session: AsyncSession, customer: Customer
) -> BodyModelResponseOut:
    consents = await _active_consents(session, customer.id)
    storage_ok = consents["MEASUREMENT_STORAGE"]
    camera_ok = consents["CAMERA_PROPORTION_CAPTURE"]
    profile = await _latest_measurement_profile(session, customer.id)

    if not storage_ok or profile is None:
        return BodyModelResponseOut(
            measurement_storage_consent=storage_ok,
            camera_proportion_consent=camera_ok,
            has_profile=profile is not None,
            has_confirmed_measurements=False,
            completeness_pct=0,
            available_fields=[],
            missing_fields=list(BODY_PROPORTION_FIELDS),
            proportions=BodyProportionsOut(),
            provenance=BodyMeasurementProvenanceOut(
                profile_id=profile.id if profile else None,
                source=profile.source if profile else None,  # type: ignore[arg-type]
                is_validated=bool(profile.is_validated) if profile else False,
                confidence=profile.confidence if profile else None,
                units=(profile.units if profile else "cm"),  # type: ignore[arg-type]
                validated_at=profile.validated_at if profile else None,
                updated_at=profile.updated_at if profile else None,
            ),
            privacy_notice=(
                "Grant MEASUREMENT_STORAGE consent and enter measurements to personalise your 3D body proportions."
                if not storage_ok
                else "No measurement profile recorded yet. Missing dimensions are shown neutrally and never invented."
            ),
        )

    decrypted = _decrypt_profile_dict(profile)
    avail: list[BodyProportionField] = []
    missing: list[BodyProportionField] = []
    prop_kwargs: dict[str, float | None] = {}
    for field in BODY_PROPORTION_FIELDS:
        val = decrypted.get(field)
        if isinstance(val, (int, float)) and val > 0:
            prop_kwargs[field] = round(float(val), 1)
            avail.append(field)
        else:
            prop_kwargs[field] = None
            missing.append(field)

    completeness = int(round((len(avail) / len(BODY_PROPORTION_FIELDS)) * 100))
    is_confirmed = bool(
        profile.source == "CUSTOMER_CONFIRMED" and profile.is_validated and len(avail) > 0
    )
    is_approved = bool(profile.is_validated and len(avail) > 0)
    high_risk_camera_fields = {"chest_cm", "waist_cm", "shoulder_cm", "hip_cm"}

    # Read optional per-field confidences & quality metadata from personalisation profile
    field_confs: dict[str, float] = {}
    rec_quality: dict[str, Any] | None = None
    pers_prof = await session.scalar(
        select(CustomerPersonalisationProfileModel).where(
            CustomerPersonalisationProfileModel.customer_id == customer.id
        )
    )
    if pers_prof and pers_prof.appearance_preferences_json:
        try:
            raw_app = json.loads(pers_prof.appearance_preferences_json)
            if isinstance(raw_app, dict):
                if isinstance(raw_app.get("_mhr_field_confidences"), dict):
                    field_confs = raw_app["_mhr_field_confidences"]
                if isinstance(raw_app.get("_mhr_quality"), dict):
                    rec_quality = raw_app["_mhr_quality"]
        except Exception:
            pass

    glb_path = get_customer_reconstructed_glb_path(customer.id)
    glb_url = (
        f"/api/commerce/intelligence/tryon/model.glb?v={int(profile.updated_at.timestamp())}"
        if glb_path is not None and profile.updated_at is not None
        else ("/api/commerce/intelligence/tryon/model.glb" if glb_path is not None else None)
    )

    details: list[MeasurementConfidenceDetailOut] = []
    for field in BODY_PROPORTION_FIELDS:
        val = prop_kwargs.get(field)
        if val is None:
            continue
        if profile.source == "CUSTOMER_CONFIRMED" and profile.is_validated:
            conf = 1.0
            eligible = True
            reason = None
        else:
            conf = float(field_confs.get(field, profile.confidence or 0.72))
            if not profile.is_validated:
                eligible = False
                reason = "Awaiting customer review & approval."
            elif field in high_risk_camera_fields and conf < 0.85:
                eligible = False
                reason = (
                    f"Camera-estimated {field.replace('_cm', '')} ({int(conf * 100)}% confidence) "
                    "is excluded from automatic sizing until confirmed with a tape measurement."
                )
            elif conf < 0.70:
                eligible = False
                reason = "Capture confidence below 0.70 threshold; recapture recommended."
            else:
                eligible = True
                reason = None
        details.append(
            MeasurementConfidenceDetailOut(
                field=field,
                value=val,
                unit=profile.units,  # type: ignore[arg-type]
                confidence=round(conf, 2),
                source=profile.source,  # type: ignore[arg-type]
                is_validated=bool(profile.is_validated),
                updated_at=profile.updated_at,
                eligible_for_auto_sizing=eligible,
                exclusion_reason=reason,
            )
        )

    return BodyModelResponseOut(
        measurement_storage_consent=True,
        camera_proportion_consent=camera_ok,
        has_profile=True,
        has_confirmed_measurements=is_approved or is_confirmed,
        completeness_pct=completeness,
        available_fields=avail,
        missing_fields=missing,
        proportions=BodyProportionsOut(**prop_kwargs),
        measurement_details=details,
        reconstructed_glb_url=glb_url,
        reconstruction_quality=rec_quality,
        provenance=BodyMeasurementProvenanceOut(
            profile_id=profile.id,
            source=profile.source,  # type: ignore[arg-type]
            is_validated=bool(profile.is_validated),
            confidence=profile.confidence,
            units=profile.units,  # type: ignore[arg-type]
            validated_at=profile.validated_at,
            updated_at=profile.updated_at,
        ),
        privacy_notice=(
            "Measurements are decrypted locally for your 3D model and never transmitted to external LLMs."
        ),
    )


async def save_camera_estimate(
    session: AsyncSession,
    customer: Customer,
    payload: CameraEstimateIn,
) -> BodyModelResponseOut:
    consents = await _active_consents(session, customer.id)
    if not consents["MEASUREMENT_STORAGE"]:
        raise ConsentRequiredError("Active MEASUREMENT_STORAGE consent is required.")
    if not consents["CAMERA_PROPORTION_CAPTURE"]:
        raise ConsentRequiredError(
            "Active CAMERA_PROPORTION_CAPTURE consent is required before saving camera-estimated proportions."
        )

    measurements: dict[str, float] = {}
    for field in BODY_PROPORTION_FIELDS:
        val = getattr(payload, field)
        if val is not None:
            measurements[field] = float(val)
    if not measurements:
        raise TryOnError("At least one proportion estimate is required.")

    existing = await _latest_measurement_profile(session, customer.id)
    if existing is None:
        await create_measurement_profile(
            session,
            customer_id=customer.id,
            payload=MeasurementProfileCreateIn(
                profile_label="Primary Body Profile",
                measurements=measurements,
                source="CAMERA_ESTIMATED",
                confidence=payload.confidence,
                units="cm",
            ),
        )
    else:
        await update_measurement_profile(
            session,
            customer_id=customer.id,
            profile_id=existing.id,
            payload=MeasurementProfileUpdateIn(
                measurements=measurements,
                source="CAMERA_ESTIMATED",
                confidence=payload.confidence,
                units="cm",
                confirm_overwrite=payload.confirm_overwrite,
            ),
        )
    return await get_body_model(session, customer)


async def _get_or_default_appearance(
    session: AsyncSession, customer_id: str
) -> AppearanceProfileOut:
    prof = await session.scalar(
        select(CustomerPersonalisationProfileModel).where(
            CustomerPersonalisationProfileModel.customer_id == customer_id
        )
    )
    if prof and prof.appearance_preferences_json:
        try:
            data = json.loads(prof.appearance_preferences_json)
            if isinstance(data, dict) and data.get("complexion_hex"):
                return AppearanceProfileOut.model_validate(data)
        except Exception:
            pass
    return AppearanceProfileOut()


async def update_appearance_profile(
    session: AsyncSession,
    customer: Customer,
    payload: AppearanceUpdateIn,
) -> AppearanceProfileOut:
    from app.commerce.intelligence.customer_intelligence import invalidate_customer_context
    from app.commerce.services.personalisation_service import _get_or_create_profile

    prof = await _get_or_create_profile(session, customer)
    app_out = AppearanceProfileOut(
        complexion_hex=payload.complexion_hex,
        complexion_label=payload.complexion_label.strip(),
        hair_style=payload.hair_style,
        hair_hex=payload.hair_hex,
        source="CUSTOMER_CONFIRMED" if payload.confirm else "CAMERA_ESTIMATED",
        is_confirmed=bool(payload.confirm),
    )
    prof.appearance_preferences_json = json.dumps(app_out.model_dump())
    prof.updated_at = _utcnow()
    await session.commit()
    invalidate_customer_context(customer.id)
    return app_out


async def save_video_capture(
    session: AsyncSession,
    customer: Customer,
    payload: VideoCalibrationIn,
) -> BodyModelResponseOut:
    consents = await _active_consents(session, customer.id)
    if not consents["MEASUREMENT_STORAGE"]:
        raise ConsentRequiredError("Active MEASUREMENT_STORAGE consent is required.")
    if not consents["CAMERA_PROPORTION_CAPTURE"]:
        raise ConsentRequiredError(
            "Active CAMERA_PROPORTION_CAPTURE consent is required for guided video capture."
        )
    if not payload.visibility_ok:
        raise TryOnError("Body visibility check failed. Ensure full-body framing before capturing.")
    if payload.lighting_score < 0.35:
        raise TryOnError("Lighting score too low for reliable calibration. Move to even indoor light.")
    if payload.framing_score < 0.45:
        raise TryOnError("Framing score too low. Step back so head-to-ankle fit inside the guide.")
    if len(payload.angles_captured) < 1:
        raise TryOnError("At least one capture angle is required.")

    measurements: dict[str, float] = {"height_cm": float(payload.height_cm)}
    for field in BODY_PROPORTION_FIELDS:
        if field == "height_cm":
            continue
        val = getattr(payload, field)
        if val is not None:
            measurements[field] = float(val)

    existing = await _latest_measurement_profile(session, customer.id)
    if existing is None:
        await create_measurement_profile(
            session,
            customer_id=customer.id,
            payload=MeasurementProfileCreateIn(
                profile_label="Guided Video Body Profile",
                measurements=measurements,
                source="CAMERA_ESTIMATED",
                confidence=payload.confidence,
                units="cm",
            ),
        )
    else:
        await update_measurement_profile(
            session,
            customer_id=customer.id,
            profile_id=existing.id,
            payload=MeasurementProfileUpdateIn(
                measurements=measurements,
                source="CAMERA_ESTIMATED",
                confidence=payload.confidence,
                units="cm",
                confirm_overwrite=payload.confirm_overwrite,
            ),
        )

    if payload.estimated_complexion_hex:
        from app.commerce.services.personalisation_service import _get_or_create_profile

        prof = await _get_or_create_profile(session, customer)
        current_app = await _get_or_default_appearance(session, customer.id)
        if not current_app.is_confirmed or payload.confirm_overwrite:
            est_app = AppearanceProfileOut(
                complexion_hex=payload.estimated_complexion_hex,
                complexion_label=(payload.estimated_complexion_label or "Camera Sampled Tone").strip(),
                hair_style=current_app.hair_style,
                hair_hex=current_app.hair_hex,
                source="CAMERA_ESTIMATED",
                is_confirmed=False,
            )
            prof.appearance_preferences_json = json.dumps(est_app.model_dump())
            prof.updated_at = _utcnow()
            await session.commit()

    return await get_body_model(session, customer)


async def reconstruct_body_from_video(
    session: AsyncSession,
    customer: Customer,
    payload: ReconstructFromVideoIn,
) -> BodyModelResponseOut:
    """Run live MediaPipe Pose + Meta MHR multi-view fitting from guided video frames."""
    consents = await _active_consents(session, customer.id)
    if not consents["MEASUREMENT_STORAGE"]:
        raise ConsentRequiredError("Active MEASUREMENT_STORAGE consent is required.")
    if not consents["CAMERA_PROPORTION_CAPTURE"]:
        raise ConsentRequiredError(
            "Active CAMERA_PROPORTION_CAPTURE consent is required for video reconstruction."
        )

    existing = await _latest_measurement_profile(session, customer.id)
    if existing is not None and existing.is_validated and not payload.confirm_overwrite:
        raise MeasurementOverwriteGuardError(
            "Confirmed measurements already exist. Set confirm_overwrite=true to replace them."
        )

    app_prof = await _get_or_default_appearance(session, customer.id)
    result = await reconstruct_from_multiview_frames(
        customer_id=customer.id,
        frames=[{"angle": f.angle, "image_b64": f.image_b64} for f in payload.frames],
        height_cm=float(payload.height_cm),
        complexion_hex=app_prof.complexion_hex,
    )

    measurements = {
        k: float(v)
        for k, v in (result.get("measurements_cm") or {}).items()
        if k in BODY_PROPORTION_FIELDS and isinstance(v, (int, float)) and v > 0
    }
    if not measurements:
        raise TryOnError("MHR reconstruction did not produce valid body measurements.")

    overall_conf = float(result.get("overall_confidence") or 0.72)

    if existing is None:
        await create_measurement_profile(
            session,
            customer_id=customer.id,
            payload=MeasurementProfileCreateIn(
                profile_label="MHR Multi-View Body Profile",
                measurements=measurements,
                source="CAMERA_ESTIMATED",
                confidence=overall_conf,
                units="cm",
            ),
        )
    else:
        await update_measurement_profile(
            session,
            customer_id=customer.id,
            profile_id=existing.id,
            payload=MeasurementProfileUpdateIn(
                measurements=measurements,
                source="CAMERA_ESTIMATED",
                confidence=overall_conf,
                units="cm",
                confirm_overwrite=payload.confirm_overwrite,
            ),
        )

    # Persist per-field MHR confidences & quality summary without creating duplicate tables
    from app.commerce.services.personalisation_service import _get_or_create_profile

    prof = await _get_or_create_profile(session, customer)
    raw_app: dict[str, Any] = {}
    if prof.appearance_preferences_json:
        try:
            loaded = json.loads(prof.appearance_preferences_json)
            if isinstance(loaded, dict):
                raw_app = loaded
        except Exception:
            pass
    raw_app.setdefault("complexion_hex", app_prof.complexion_hex)
    raw_app.setdefault("complexion_label", app_prof.complexion_label)
    raw_app.setdefault("hair_style", app_prof.hair_style)
    raw_app.setdefault("hair_hex", app_prof.hair_hex)
    raw_app.setdefault("source", app_prof.source)
    raw_app.setdefault("is_confirmed", app_prof.is_confirmed)
    raw_app["_mhr_field_confidences"] = result.get("field_confidences") or {}
    raw_app["_mhr_quality"] = {
        "fit_time_s": result.get("fit_time_s"),
        "views_submitted": result.get("views_submitted"),
        "valid_views": result.get("valid_views"),
        "mean_visibility": result.get("mean_visibility"),
        "mean_lighting": result.get("mean_lighting"),
        "vertices": result.get("vertices"),
        "faces": result.get("faces"),
    }
    prof.appearance_preferences_json = json.dumps(raw_app)
    prof.updated_at = _utcnow()
    await session.commit()

    return await get_body_model(session, customer)


async def approve_reconstructed_profile(
    session: AsyncSession,
    customer: Customer,
) -> BodyModelResponseOut:
    """Record explicit customer approval while preserving CAMERA_ESTIMATED provenance."""
    consents = await _active_consents(session, customer.id)
    if not consents["MEASUREMENT_STORAGE"]:
        raise ConsentRequiredError("Active MEASUREMENT_STORAGE consent is required.")

    existing = await _latest_measurement_profile(session, customer.id)
    if existing is None:
        raise MeasurementNotFoundError("No reconstructed measurement profile found to approve.")

    now = _utcnow()
    existing.is_validated = True
    existing.validated_at = now
    existing.updated_at = now
    # Preserve existing.source (e.g. CAMERA_ESTIMATED) — never overwrite with CUSTOMER_CONFIRMED
    await session.commit()
    return await get_body_model(session, customer)


async def confirm_measurements(
    session: AsyncSession,
    customer: Customer,
    payload: ConfirmMeasurementsIn,
) -> BodyModelResponseOut:
    consents = await _active_consents(session, customer.id)
    if not consents["MEASUREMENT_STORAGE"]:
        raise ConsentRequiredError("Active MEASUREMENT_STORAGE consent is required.")

    existing = await _latest_measurement_profile(session, customer.id)
    merged: dict[str, float] = {}
    if existing is not None:
        merged.update(_decrypt_profile_dict(existing))
    for field in BODY_PROPORTION_FIELDS:
        val = getattr(payload, field)
        if val is not None:
            merged[field] = float(val)

    if not merged:
        raise TryOnError("Provide at least one measurement to confirm.")

    if existing is None:
        await create_measurement_profile(
            session,
            customer_id=customer.id,
            payload=MeasurementProfileCreateIn(
                profile_label="Primary Body Profile",
                measurements=merged,
                source="CUSTOMER_CONFIRMED",
                confidence=1.0,
                units="cm",
            ),
        )
    else:
        await update_measurement_profile(
            session,
            customer_id=customer.id,
            profile_id=existing.id,
            payload=MeasurementProfileUpdateIn(
                measurements=merged,
                source="CUSTOMER_CONFIRMED",
                confidence=1.0,
                units="cm",
                confirm_overwrite=True,
            ),
        )
    return await get_body_model(session, customer)


def _compute_fit_zones(
    *,
    archetype: GarmentArchetype,
    body_table: dict[str, dict[str, list[float]]],
    target_size: str | None,
    proportions: BodyProportionsOut,
) -> tuple[list[TryOnFitZoneOut], list[str], list[str]]:
    zones: list[TryOnFitZoneOut] = []
    tight: list[str] = []
    loose: list[str] = []
    bounds = body_table.get(target_size or "", {})

    def _eval_zone(
        zone: Any,
        label: str,
        user_val: float | None,
        rng: list[float] | None,
    ) -> None:
        if user_val is None or not rng or len(rng) != 2:
            zones.append(
                TryOnFitZoneOut(
                    zone=zone,
                    label=label,
                    status="UNVERIFIED",
                    delta_cm=None,
                    note="Customer measurement or verified garment bound not available for this zone.",
                )
            )
            return
        lo, hi = rng
        mid = (lo + hi) / 2.0
        delta = round(user_val - mid, 1)
        if user_val > hi + 2.0:
            status_val = "TIGHT"
            tight.append(label)
            note = f"Your {label.lower()} ({user_val} cm) exceeds size {target_size} upper bound ({hi} cm)."
        elif user_val > hi:
            status_val = "SNUG"
            tight.append(label)
            note = f"Close fit at the {label.lower()} ({user_val} cm vs {lo}–{hi} cm)."
        elif user_val < lo - 2.0:
            status_val = "LOOSE"
            loose.append(label)
            note = f"Generous ease at the {label.lower()} ({user_val} cm below {lo} cm)."
        elif user_val < lo:
            status_val = "RELAXED"
            loose.append(label)
            note = f"Relaxed drape at the {label.lower()} ({user_val} cm vs {lo}–{hi} cm)."
        else:
            status_val = "OPTIMAL"
            note = f"Within target range for size {target_size} ({lo}–{hi} cm)."
        zones.append(
            TryOnFitZoneOut(
                zone=zone,
                label=label,
                status=status_val,  # type: ignore[arg-type]
                delta_cm=delta,
                note=note,
            )
        )

    if archetype in ("TOPS_SHIRT", "TOPS_TEE", "TOPS_KNITWEAR", "OUTERWEAR", "UNDERWEAR_TOP"):
        _eval_zone("chest", "Chest", proportions.chest_cm, bounds.get("chest_cm"))
        _eval_zone("shoulders", "Shoulders", proportions.shoulder_cm, bounds.get("shoulder_cm"))
        _eval_zone("waist", "Midsection / Waist", proportions.waist_cm, None)
    elif archetype in ("TROUSERS", "DENIM", "UNDERWEAR_BOTTOM", "ACCESSORIES_BELT"):
        _eval_zone("waist", "Waist", proportions.waist_cm, bounds.get("waist_cm"))
        _eval_zone("hips", "Seat / Hip", proportions.hip_cm, bounds.get("hip_cm"))
        _eval_zone("length", "Inseam", proportions.inseam_cm, None)
    elif archetype in ("FOOTWEAR_LOW", "FOOTWEAR_BOOT"):
        _eval_zone("footwear", "Foot Length", None, bounds.get("foot_length_cm"))

    return zones, tight, loose


async def build_tryon_session(
    session: AsyncSession,
    customer: Customer,
    payload: TryOnSessionIn,
) -> TryOnSessionOut:
    stmt = (
        select(Product)
        .options(
            selectinload(Product.variants),
            selectinload(Product.images),
            selectinload(Product.category),
            selectinload(Product.department),
        )
        .where(Product.is_active.is_(True))
    )
    if payload.product_id:
        stmt = stmt.where(Product.id == payload.product_id)
    elif payload.product_slug:
        stmt = stmt.where(Product.slug == payload.product_slug)
    else:
        raise TryOnError("Provide product_id or product_slug.")

    product = await session.scalar(stmt)
    if product is None:
        raise TryOnNotFoundError("Product not found.")

    body_model = await get_body_model(session, customer)
    archetype, supports_3d, limitation_note = _infer_garment_archetype(product)
    _, fit_cls, body_table, _, _ = _infer_product_sizing_profile(product)

    is_enquiry_only = bool(product.approval_status == "COMING_SOON")
    is_purchasable = (not is_enquiry_only) and any(
        v.is_active and v.stock_quantity > 0 for v in product.variants
    )

    # Colourways
    color_map: dict[str, TryOnColorwayOut] = {}
    primary_img = next((img.image_path for img in product.images if img.image_path), None)
    for v in product.variants:
        if not v.is_active:
            continue
        cname = v.color_name or "Standard"
        if cname not in color_map:
            color_map[cname] = TryOnColorwayOut(
                name=cname,
                hex=_color_hex(cname),
                image_url=primary_img,
                in_stock=(not is_enquiry_only) and v.stock_quantity > 0,
            )
        elif (not is_enquiry_only) and v.stock_quantity > 0:
            color_map[cname].in_stock = True

    available_colors = list(color_map.values())
    selected_color = (
        payload.color_name
        if payload.color_name and payload.color_name in color_map
        else (available_colors[0].name if available_colors else None)
    )

    # Size options for selected colour
    size_seen: dict[str, TryOnSizeOptionOut] = {}
    for v in product.variants:
        if not v.is_active:
            continue
        if selected_color and v.color_name != selected_color:
            continue
        sz = v.size or "One Size"
        purchasable_sz = (not is_enquiry_only) and v.stock_quantity > 0
        if sz not in size_seen:
            size_seen[sz] = TryOnSizeOptionOut(
                size=sz,
                in_stock=v.stock_quantity > 0,
                stock_quantity=0 if is_enquiry_only else v.stock_quantity,
                is_purchasable=purchasable_sz,
            )
    size_options = list(size_seen.values())

    # Deterministic Fit Recommendation
    suggested_size: str | None = None
    alternative_sizes: list[str] = []
    rec_confidence: Any = None
    rec_explanation = (
        "Add confirmed measurements in your Profile or below to calculate a deterministic size recommendation."
    )

    if body_model.measurement_storage_consent and body_model.has_confirmed_measurements:
        try:
            fit_rec = await recommend_fit(
                session,
                product.slug,
                FitRecommendationIn(use_saved_profile=True),
                customer=customer,
            )
            suggested_size = fit_rec.recommended_size
            alternative_sizes = fit_rec.alternative_sizes
            rec_confidence = fit_rec.confidence
            rec_explanation = fit_rec.explanation
        except Exception:
            pass

    if is_enquiry_only:
        suggested_size = None
        alternative_sizes = []
        rec_explanation = (
            "This product is currently available by enquiry only. Purchasable size recommendations are disabled."
        )

    selected_size = payload.size
    if not selected_size:
        selected_size = suggested_size or (size_options[0].size if size_options else None)

    selected_variant_id: str | None = None
    if selected_size:
        for v in product.variants:
            if (
                v.is_active
                and (not selected_color or v.color_name == selected_color)
                and v.size == selected_size
            ):
                selected_variant_id = v.id
                break

    fit_zones, tight_areas, loose_areas = _compute_fit_zones(
        archetype=archetype,
        body_table=body_table,
        target_size=selected_size,
        proportions=body_model.proportions,
    )
    appearance = await _get_or_default_appearance(session, customer.id)
    matched_img = None
    if selected_color:
        sc_lower = selected_color.lower()
        matched_img = next(
            (
                img.image_path
                for img in product.images
                if img.image_path and sc_lower in (img.image_path + " " + (img.alt_text or "")).lower()
            ),
            None,
        )
    if not matched_img:
        matched_img = primary_img

    from app.commerce.intelligence.garment_fitter import SUPPORTED_GARMENT_SLUGS

    garment_glb_url: str | None = None
    if body_model.reconstructed_glb_url and product.slug in SUPPORTED_GARMENT_SLUGS:
        sz_q = selected_size or "M"
        col_q = selected_color or "Stone"
        garment_glb_url = (
            f"/api/commerce/intelligence/tryon/garment.glb"
            f"?product_slug={product.slug}&size={sz_q}&color={col_q}"
        )

    return TryOnSessionOut(
        product_id=product.id,
        product_slug=product.slug,
        product_name=product.name,
        department=product.department.name if product.department else "Clothing",
        category=product.category.name if product.category else "Apparel",
        price_paise=product.price_paise,
        is_enquiry_only=is_enquiry_only,
        is_purchasable=is_purchasable,
        supports_3d=supports_3d,
        archetype=archetype,
        fit_classification=fit_cls,
        geometry_fidelity="PROPORTIONAL_SHELL" if supports_3d else "UNSUPPORTED_2D_ONLY",
        limitation_note=limitation_note,
        selected_color=selected_color,
        selected_color_hex=_color_hex(selected_color),
        selected_size=selected_size,
        selected_variant_id=selected_variant_id,
        garment_texture_url=matched_img,
        garment_glb_url=garment_glb_url,
        appearance=appearance,
        available_colors=available_colors,
        size_options=size_options,
        suggested_size=suggested_size,
        alternative_sizes=alternative_sizes,
        recommendation_confidence=rec_confidence,
        recommendation_explanation=rec_explanation,
        deterministic_vs_visual_note=(
            "Size guidance is computed deterministically from your measurements and AUREN size bounds. "
            "The 3D viewer renders a proportional shell approximation for visual orientation."
        ),
        tight_areas=tight_areas,
        loose_areas=loose_areas,
        fit_zones=fit_zones,
        body_model=body_model,
    )


def _serialize_saved_tryon(row: OutfitVisualizationModel) -> TryOnSavedItemOut:
    meta: dict[str, Any] = {}
    try:
        meta = json.loads(row.prompt_text or "{}")
    except json.JSONDecodeError:
        meta = {}
    items = json.loads(row.resolved_items_json or "[]")
    first_item = items[0] if items else {}
    return TryOnSavedItemOut(
        id=row.id,
        customer_id=row.customer_id,
        title=row.title,
        product_id=first_item.get("item_id"),
        product_slug=first_item.get("slug"),
        product_name=first_item.get("name", row.title),
        color_name=meta.get("color_name"),
        size=meta.get("size"),
        archetype=meta.get("archetype"),
        suggested_size=meta.get("suggested_size"),
        provenance_source=meta.get("provenance_source"),
        image_url=first_item.get("image_url"),
        is_purchasable=first_item.get("is_purchasable"),
        disclosure=TRYON_DISCLOSURE,
        created_at=row.created_at,
    )


async def save_tryon_visualization(
    session: AsyncSession,
    customer: Customer,
    payload: TryOnSaveIn,
) -> TryOnSavedItemOut:
    if payload.idempotency_key:
        existing = await session.scalar(
            select(OutfitVisualizationModel).where(
                OutfitVisualizationModel.idempotency_key == payload.idempotency_key,
                OutfitVisualizationModel.customer_id == customer.id,
                OutfitVisualizationModel.is_deleted.is_(False),
            )
        )
        if existing is not None:
            return _serialize_saved_tryon(existing)

    tryon_session = await build_tryon_session(
        session,
        customer,
        TryOnSessionIn(
            product_id=payload.product_id,
            color_name=payload.color_name,
            size=payload.size,
        ),
    )

    product = await session.scalar(
        select(Product)
        .options(selectinload(Product.images))
        .where(Product.id == tryon_session.product_id)
    )
    img_url = next((img.image_path for img in (product.images if product else []) if img.image_path), None)

    resolved_items = [
        {
            "source": "CATALOGUE",
            "item_id": tryon_session.product_id,
            "slug": tryon_session.product_slug,
            "name": tryon_session.product_name,
            "category": tryon_session.category,
            "colors": [tryon_session.selected_color] if tryon_session.selected_color else [],
            "image_url": img_url,
            "is_purchasable": tryon_session.is_purchasable,
        }
    ]

    # Non-PII snapshot metadata only (never raw measurements)
    snapshot_meta = {
        "color_name": tryon_session.selected_color,
        "size": tryon_session.selected_size,
        "archetype": tryon_session.archetype,
        "suggested_size": tryon_session.suggested_size,
        "provenance_source": tryon_session.body_model.provenance.source,
        "notes": (payload.notes or "").strip() or None,
    }

    now = _utcnow()
    row = OutfitVisualizationModel(
        id=str(uuid.uuid4()),
        customer_id=customer.id,
        title=(payload.title or f"{tryon_session.product_name} — 3D Try-On")[:160],
        scene="Warm Stone Studio",
        visual_style="3D_TRY_ON",
        product_ids_json=json.dumps([tryon_session.product_id]),
        wardrobe_item_ids_json="[]",
        resolved_items_json=json.dumps(resolved_items),
        prompt_text=json.dumps(snapshot_meta),
        provider_name="AUREN_3D_PROPORTION_ENGINE",
        model_name=tryon_session.archetype,
        generation_status="GENERATED",
        is_ai_generated=False,
        idempotency_key=payload.idempotency_key or f"tryon-{uuid.uuid4()}",
        is_saved=True,
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return _serialize_saved_tryon(row)


async def list_tryon_visualizations(
    session: AsyncSession, customer: Customer
) -> list[TryOnSavedItemOut]:
    rows = (
        await session.scalars(
            select(OutfitVisualizationModel)
            .where(
                OutfitVisualizationModel.customer_id == customer.id,
                OutfitVisualizationModel.visual_style == "3D_TRY_ON",
                OutfitVisualizationModel.is_deleted.is_(False),
            )
            .order_by(OutfitVisualizationModel.created_at.desc())
        )
    ).all()
    return [_serialize_saved_tryon(r) for r in rows]


async def delete_tryon_visualization(
    session: AsyncSession, customer: Customer, visualization_id: str
) -> None:
    row = await session.scalar(
        select(OutfitVisualizationModel).where(
            OutfitVisualizationModel.id == visualization_id,
            OutfitVisualizationModel.visual_style == "3D_TRY_ON",
            OutfitVisualizationModel.is_deleted.is_(False),
        )
    )
    if row is None:
        raise GatewayNotFoundError("Try-on visualisation not found.")
    if row.customer_id != customer.id:
        raise GatewayPermissionError("Access denied: visualisation belongs to another customer.")
    row.is_deleted = True
    row.updated_at = _utcnow()
    await session.commit()
