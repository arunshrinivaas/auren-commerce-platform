"""Phase 2 security, encryption, consent, membership, RBAC, and curation tests."""

import os
import shutil
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.commerce.bootstrap_admin import bootstrap_admin_account
from app.commerce.migrations import run_commerce_migrations, verify_sqlite_integrity
from app.commerce.models import (
    ConsentAuditLog,
    Customer,
    CustomerConsent,
    CustomerMembership,
    CustomerMeasurementProfile,
    MeasurementAccessLog,
    MembershipAuditLog,
    Product,
    RoleAuditLog,
)
from app.commerce.schemas.privacy import ConsentUpdateIn, MeasurementProfileCreateIn
from app.commerce.services.entitlement_service import resolve_customer_entitlements
from app.commerce.services.privacy_service import (
    create_measurement_profile,
    rotate_measurement_keys,
    update_consent,
)
from app.core.encryption import (
    KeyUnavailableError,
    MeasurementDecryptionError,
    MeasurementKeyRing,
    decrypt_measurements,
    encrypt_measurements,
)

LIVE_DB_PATH = Path(__file__).resolve().parents[1] / "auren_commerce.db"


def test_aes256_gcm_roundtrip_aad_tamper_and_missing_key_fail_closed() -> None:
    """Verify AES-256-GCM round-trip, AAD tamper rejection, and fail-closed unknown key version."""
    ring = MeasurementKeyRing(current_version=1, current_key=os.urandom(32))
    env = encrypt_measurements(
        {"waist_cm": 81.5, "hip_cm": 98.0},
        customer_id="cust-1",
        profile_id="prof-1",
        keyring=ring,
    )
    assert env.key_version == 1
    assert env.payload_version == 1

    decrypted = decrypt_measurements(
        ciphertext=env.ciphertext,
        nonce=env.nonce,
        key_version=env.key_version,
        payload_version=env.payload_version,
        customer_id="cust-1",
        profile_id="prof-1",
        keyring=ring,
    )
    assert decrypted == {"waist_cm": 81.5, "hip_cm": 98.0}

    # AAD tampering (wrong customer_id or profile_id) must fail
    with pytest.raises(MeasurementDecryptionError):
        decrypt_measurements(
            ciphertext=env.ciphertext,
            nonce=env.nonce,
            key_version=env.key_version,
            payload_version=env.payload_version,
            customer_id="cust-2",
            profile_id="prof-1",
            keyring=ring,
        )

    # Unknown historical key_version must fail closed (never use ephemeral key)
    ring_without_v1 = MeasurementKeyRing(current_version=2, current_key=os.urandom(32))
    with pytest.raises(KeyUnavailableError):
        decrypt_measurements(
            ciphertext=env.ciphertext,
            nonce=env.nonce,
            key_version=1,
            payload_version=1,
            customer_id="cust-1",
            profile_id="prof-1",
            keyring=ring_without_v1,
        )


@pytest.mark.asyncio
async def test_resumable_crash_safe_key_rotation(test_session_factory) -> None:
    """Verify batch key rotation authenticates old AAD, handles mid-batch crash, and resumes cleanly."""
    key_v1 = os.urandom(32)
    key_v2 = os.urandom(32)
    ring_v1 = MeasurementKeyRing(current_version=1, current_key=key_v1)
    ring_v2 = MeasurementKeyRing(
        current_version=2, current_key=key_v2, previous_keys={1: key_v1}
    )

    async with test_session_factory() as session:
        cust = Customer(
            email="rotate@example.com",
            password_hash="hash",
            first_name="R",
            last_name="K",
            role="CUSTOMER",
        )
        session.add(cust)
        await session.flush()
        await update_consent(
            session,
            customer_id=cust.id,
            actor_id=cust.id,
            payload=ConsentUpdateIn(consent_type="MEASUREMENT_STORAGE", granted=True),
        )
        for idx in range(3):
            await create_measurement_profile(
                session,
                customer_id=cust.id,
                payload=MeasurementProfileCreateIn(
                    profile_label=f"P{idx}", measurements={"waist": 80.0 + idx}
                ),
                keyring=ring_v1,
            )

        # Simulate crash after 1 batch of size 2
        with pytest.raises(RuntimeError, match="Simulated crash"):
            await rotate_measurement_keys(
                session, keyring=ring_v2, batch_size=2, fail_after_batches=1
            )

        # 2 rotated, 1 still at key_version=1
        profiles = (
            await session.scalars(
                select(CustomerMeasurementProfile).where(
                    CustomerMeasurementProfile.customer_id == cust.id
                )
            )
        ).all()
        assert sorted(p.key_version for p in profiles) == [1, 2, 2]

        # Resume rotation cleanly
        res = await rotate_measurement_keys(session, keyring=ring_v2, batch_size=2)
        assert res["rotated"] == 1

        profiles_after = (
            await session.scalars(
                select(CustomerMeasurementProfile).where(
                    CustomerMeasurementProfile.customer_id == cust.id
                )
            )
        ).all()
        assert all(p.key_version == 2 for p in profiles_after)

        # All 3 decrypt with key_v2 ONLY (key_v1 no longer needed)
        ring_v2_only = MeasurementKeyRing(current_version=2, current_key=key_v2)
        for p in profiles_after:
            assert p.encrypted_payload is not None and p.nonce is not None
            data = decrypt_measurements(
                ciphertext=p.encrypted_payload,
                nonce=p.nonce,
                key_version=p.key_version,
                payload_version=p.payload_version,
                customer_id=cust.id,
                profile_id=p.id,
                keyring=ring_v2_only,
            )
            assert "waist" in data


@pytest.mark.asyncio
async def test_consent_revocation_atomicity_and_idor_protection(
    client: AsyncClient, test_session_factory
) -> None:
    """Verify consent gating, atomic revocation purge, audit survival, and IDOR isolation."""
    # Register Customer A
    reg_a = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "custA@example.com",
            "password": "StrongPassword123!",
            "first_name": "Cust",
            "last_name": "A",
        },
    )
    assert reg_a.status_code == 201
    cust_a_id = reg_a.json()["customer"]["id"]
    token_a = reg_a.json()["token"]["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # Saving measurements without consent -> 403
    no_consent = await client.post(
        "/api/v1/account/measurements",
        json={"profile_label": "Primary", "measurements": {"waist_cm": 82.0}},
        headers=headers_a,
    )
    assert no_consent.status_code == 403

    # Grant consent & save measurement
    grant_res = await client.post(
        "/api/v1/account/consents",
        json={"consent_type": "MEASUREMENT_STORAGE", "granted": True},
        headers=headers_a,
    )
    assert grant_res.status_code == 200
    assert grant_res.json()["granted"] is True

    m_res = await client.post(
        "/api/v1/account/measurements",
        json={"profile_label": "Primary", "measurements": {"waist_cm": 82.0}},
        headers=headers_a,
    )
    assert m_res.status_code == 201
    profile_id = m_res.json()["id"]

    # Register Customer B -> cannot access or delete Customer A's profile
    reg_b = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "custB@example.com",
            "password": "StrongPassword123!",
            "first_name": "Cust",
            "last_name": "B",
        },
    )
    assert reg_b.status_code == 201
    token_b = reg_b.json()["token"]["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}
    b_list = await client.get("/api/v1/account/measurements", headers=headers_b)
    assert b_list.status_code == 200
    assert b_list.json() == []
    b_del = await client.delete(
        f"/api/v1/account/measurements/{profile_id}", headers=headers_b
    )
    assert b_del.status_code == 404

    # Simulated purge failure rolls back revocation
    async with test_session_factory() as session:
        def _boom():
            raise RuntimeError("Simulated purge failure")

        with pytest.raises(RuntimeError, match="Simulated purge failure"):
            await update_consent(
                session,
                customer_id=cust_a_id,
                actor_id=cust_a_id,
                payload=ConsentUpdateIn(consent_type="MEASUREMENT_STORAGE", granted=False),
                purge_hook=_boom,
            )
        await session.rollback()

        consent_row = await session.scalar(
            select(CustomerConsent).where(
                CustomerConsent.customer_id == cust_a_id,
                CustomerConsent.consent_type == "MEASUREMENT_STORAGE",
            )
        )
        assert consent_row is not None and consent_row.granted is True

        # Now revoke cleanly and verify purge + audit survival
        rev = await update_consent(
            session,
            customer_id=cust_a_id,
            actor_id=cust_a_id,
            payload=ConsentUpdateIn(consent_type="MEASUREMENT_STORAGE", granted=False),
        )
        assert rev.granted is False

        # Repeated revocation is idempotent
        rev2 = await update_consent(
            session,
            customer_id=cust_a_id,
            actor_id=cust_a_id,
            payload=ConsentUpdateIn(consent_type="MEASUREMENT_STORAGE", granted=False),
        )
        assert rev2.granted is False

        prof = await session.scalar(
            select(CustomerMeasurementProfile).where(
                CustomerMeasurementProfile.id == profile_id
            )
        )
        assert prof is not None
        assert prof.is_active is False
        assert prof.encrypted_payload is None

        audits = (
            await session.scalars(
                select(ConsentAuditLog).where(ConsentAuditLog.customer_id == cust_a_id)
            )
        ).all()
        assert [a.action for a in audits] == ["GRANTED", "REVOKED", "REVOKE_IDEMPOTENT"]

        access_logs = (
            await session.scalars(
                select(MeasurementAccessLog).where(
                    MeasurementAccessLog.customer_id == cust_a_id
                )
            )
        ).all()
        assert any(l.action == "PURGE_ON_REVOCATION" for l in access_logs)


@pytest.mark.asyncio
async def test_membership_resolution_expiry_and_single_active_constraint(
    client: AsyncClient, test_session_factory
) -> None:
    """Verify deterministic read-only membership resolution, expiry fallback, and DB constraint."""
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "member@example.com",
            "password": "StrongPassword123!",
            "first_name": "M",
            "last_name": "T",
        },
    )
    assert reg.status_code == 201
    cust_id = reg.json()["customer"]["id"]
    token = reg.json()["token"]["access_token"]

    # Default is STANDARD
    me = await client.get(
        "/api/v1/membership/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me.status_code == 200
    assert me.json()["effective_tier"] == "STANDARD"

    async with test_session_factory() as session:
        # Insert an expired PRIVE ACTIVE row -> read-only resolution returns STANDARD without mutating DB
        expired_row = CustomerMembership(
            customer_id=cust_id,
            tier_code="PRIVE",
            status="ACTIVE",
            started_at=datetime.now(timezone.utc) - timedelta(days=40),
            expires_at=datetime.now(timezone.utc) - timedelta(days=1),
        )
        session.add(expired_row)
        await session.commit()

        resolved = await resolve_customer_entitlements(session, cust_id)
        assert resolved.effective_tier == "STANDARD"
        assert resolved.is_expired is True
        assert resolved.status == "EXPIRED"

        # DB row remains untouched (pure read-only)
        await session.refresh(expired_row)
        assert expired_row.status == "ACTIVE"

        # Partial unique index prevents a second ACTIVE row for same customer
        session.add(
            CustomerMembership(
                customer_id=cust_id,
                tier_code="ATELIER",
                status="ACTIVE",
            )
        )
        with pytest.raises(IntegrityError):
            await session.commit()
        await session.rollback()


@pytest.mark.asyncio
async def test_rbac_bootstrap_privilege_escalation_and_product_approval(
    client: AsyncClient, test_session_factory
) -> None:
    """Verify admin bootstrap, RBAC blocking, DRAFT product hiding, similarity check, and approval."""
    # 1. Customer registration cannot self-promote
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "buyer@example.com",
            "password": "StrongPassword123!",
            "first_name": "Buyer",
            "last_name": "One",
        },
    )
    assert reg.status_code == 201
    buyer_id = reg.json()["customer"]["id"]
    buyer_headers = {"Authorization": f"Bearer {reg.json()['token']['access_token']}"}

    # Customer blocked from admin & curation endpoints -> 403
    assert (
        await client.post(
            f"/api/v1/admin/customers/{buyer_id}/role",
            json={"role": "ADMIN", "reason": "Hack"},
            headers=buyer_headers,
        )
    ).status_code == 403
    assert (
        await client.post(
            "/api/v1/curation/products/similarity-check",
            json={"department_slug": "clothing", "name": "Test"},
            headers=buyer_headers,
        )
    ).status_code == 403

    # 2. Bootstrap initial ADMIN via CLI service
    async with test_session_factory() as session:
        admin = await bootstrap_admin_account(
            session, email="admin@auren.com", password="AdminPassword123!"
        )
        assert admin.role == "ADMIN"

        # Refuses second bootstrap without force_promote
        with pytest.raises(RuntimeError):
            await bootstrap_admin_account(
                session, email="admin2@auren.com", password="AdminPassword123!"
            )

        audit = await session.scalar(
            select(RoleAuditLog).where(RoleAuditLog.customer_id == admin.id)
        )
        assert audit is not None and audit.actor_id == "SYSTEM_BOOTSTRAP"

    # Log in as ADMIN
    login_admin = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@auren.com", "password": "AdminPassword123!"},
    )
    assert login_admin.status_code == 200
    admin_headers = {
        "Authorization": f"Bearer {login_admin.json()['token']['access_token']}"
    }

    # Grant PRIVE membership to buyer -> check MembershipAuditLog
    grant_mem = await client.post(
        f"/api/v1/admin/memberships/{buyer_id}",
        json={
            "action": "GRANT",
            "tier_code": "PRIVE",
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
            "reason": "VIP invite",
        },
        headers=admin_headers,
    )
    assert grant_mem.status_code == 200
    assert grant_mem.json()["effective_tier"] == "PRIVE"

    # Create DRAFT product -> hidden from public /products and /products/{slug}
    draft_res = await client.post(
        "/api/v1/curation/products",
        json={
            "slug": "draft-poplin-overshirt",
            "sku_prefix": "AUR-DR-001",
            "name": "Boxy Poplin Overshirt",
            "subtitle": "Crisp high-twist cotton poplin",
            "description": "Draft overshirt for similarity and approval testing.",
            "price_paise": 680000,
            "category_slug": "shirts",
            "department_slug": "clothing",
            "design_identity_summary": "Boxy high-twist cotton poplin overshirt",
        },
        headers=admin_headers,
    )
    assert draft_res.status_code == 201
    draft_data = draft_res.json()
    assert draft_data["approval_status"] == "DRAFT"
    assert "similarity_report" in draft_data

    # Public API must NOT expose DRAFT product
    assert (await client.get("/api/v1/products/draft-poplin-overshirt")).status_code == 404
    pub_list = (await client.get("/api/v1/products?page_size=48")).json()
    assert all(p["slug"] != "draft-poplin-overshirt" for p in pub_list["items"])

    # Approve via curation review -> now visible
    review_res = await client.post(
        f"/api/v1/curation/products/{draft_data['product_id']}/review",
        json={"decision": "APPROVED", "review_notes": "Approved for seasonal release"},
        headers=admin_headers,
    )
    assert review_res.status_code == 200
    assert review_res.json()["approval_status"] == "APPROVED"
    assert (await client.get("/api/v1/products/draft-poplin-overshirt")).status_code == 200


@pytest.mark.skipif(not LIVE_DB_PATH.exists(), reason="auren_commerce.db not present")
def test_migration_005_on_live_copy_preserves_approved_products(tmp_path: Path) -> None:
    """Apply migration 005 on a copy of auren_commerce.db and verify integrity & 10 APPROVED products."""
    copy_db = tmp_path / "live_m6b_copy.db"
    shutil.copy2(LIVE_DB_PATH, copy_db)

    run_commerce_migrations(f"sqlite+aiosqlite:///{copy_db}")
    assert run_commerce_migrations(f"sqlite+aiosqlite:///{copy_db}") == []

    conn = sqlite3.connect(copy_db)
    conn.execute("PRAGMA foreign_keys = ON")
    verify_sqlite_integrity(conn)
    approved_count = conn.execute(
        "SELECT COUNT(*) FROM products WHERE approval_status = 'APPROVED'"
    ).fetchone()[0]
    assert approved_count == 10
    conn.close()


@pytest.mark.asyncio
async def test_measurement_profile_update_versioning_bounds_and_consent_history(
    client: AsyncClient,
) -> None:
    """Verify profile update increments version, enforces bounds & ownership, and retains consent audit."""
    reg_a = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "m8c-owner@example.com",
            "password": "StrongPassword123!",
            "first_name": "Owner",
            "last_name": "User",
        },
    )
    assert reg_a.status_code == 201
    headers_a = {"Authorization": f"Bearer {reg_a.json()['token']['access_token']}"}

    reg_b = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "m8c-other@example.com",
            "password": "StrongPassword123!",
            "first_name": "Other",
            "last_name": "User",
        },
    )
    assert reg_b.status_code == 201
    headers_b = {"Authorization": f"Bearer {reg_b.json()['token']['access_token']}"}

    # Grant MEASUREMENT_STORAGE
    assert (
        await client.post(
            "/api/v1/account/consents",
            json={"consent_type": "MEASUREMENT_STORAGE", "granted": True},
            headers=headers_a,
        )
    ).status_code == 200

    # Physical bounds enforced -> 422
    bad_meas = await client.post(
        "/api/v1/account/measurements",
        json={"profile_label": "Invalid", "measurements": {"waist_cm": 5.0}},
        headers=headers_a,
    )
    assert bad_meas.status_code == 422

    # Create valid profile -> v1
    created = await client.post(
        "/api/v1/account/measurements",
        json={"profile_label": "Primary", "measurements": {"waist_cm": 82.0, "hip_cm": 96.0}},
        headers=headers_a,
    )
    assert created.status_code == 201
    pdata = created.json()
    assert pdata["measurement_version"] == 1
    pid = pdata["id"]

    # Update profile -> v2
    updated = await client.put(
        f"/api/v1/account/measurements/{pid}",
        json={"profile_label": "Primary Tailored", "measurements": {"waist_cm": 83.5, "hip_cm": 96.0}},
        headers=headers_a,
    )
    assert updated.status_code == 200
    assert updated.json()["measurement_version"] == 2
    assert updated.json()["measurements"]["waist_cm"] == 83.5

    # IDOR update by user B -> 404 (consent check or not found; grant B consent first to test ownership)
    await client.post(
        "/api/v1/account/consents",
        json={"consent_type": "MEASUREMENT_STORAGE", "granted": True},
        headers=headers_b,
    )
    idor_put = await client.put(
        f"/api/v1/account/measurements/{pid}",
        json={"profile_label": "Hijack"},
        headers=headers_b,
    )
    assert idor_put.status_code == 404

    # Revoke consent -> profile purged, audit history preserved
    assert (
        await client.post(
            "/api/v1/account/consents",
            json={"consent_type": "MEASUREMENT_STORAGE", "granted": False},
            headers=headers_a,
        )
    ).status_code == 200

    assert (await client.get("/api/v1/account/measurements", headers=headers_a)).json() == []
    history = (await client.get("/api/v1/account/consents/history", headers=headers_a)).json()
    actions = [h["action"] for h in history]
    assert "GRANTED" in actions
    assert "REVOKED" in actions
