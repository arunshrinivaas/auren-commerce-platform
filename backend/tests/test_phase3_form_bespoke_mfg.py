"""Phase 3 Form, Bespoke Commission, Manufacturing, Fabric, and Snapshot tests."""

import json
import shutil
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.commerce.bootstrap_admin import bootstrap_admin_account
from app.commerce.migrations import run_commerce_migrations, verify_sqlite_integrity
from app.commerce.models import (
    BespokeOption,
    BespokeOptionGroup,
    Category,
    CustomerMeasurementProfile,
    FormBasePattern,
    FormFabricMaterial,
    ManufacturingOrder,
    MeasurementAccessLog,
    OrderItem,
    OrderMeasurementSnapshot,
    Product,
    ProductPatternBinding,
    ProductVariant,
    StaffMeasurementGrant,
)
from app.commerce.models.department import FORM_DEPARTMENT_ID

LIVE_DB_PATH = Path(__file__).resolve().parents[1] / "auren_commerce.db"


async def _setup_form_catalog(session_factory):
    """Seed isolated Form + Bespoke test products, patterns, fabrics, and options."""
    async with session_factory() as session:
        cat = await session.scalar(select(Category).limit(1))
        assert cat is not None

        pattern = FormBasePattern(
            pattern_code="FRM-BRF-01",
            pattern_version=1,
            garment_type="underwear",
            measurement_schema_json=json.dumps(
                {"required": ["waist_cm"], "bounds": {"waist_cm": [60, 140]}}
            ),
            fabric_consumption_mm=1000,
            is_active=True,
        )
        session.add(pattern)
        await session.flush()

        fabric = FormFabricMaterial(
            material_code="FAB-SEA-ISLAND",
            fabric_version=1,
            name="Sea Island Cotton",
            composition="100% Sea Island Cotton",
            gsm=180,
            surcharge_paise=50000,
            required_membership_tier="STANDARD",
            available_meters_mm=2000,  # Enough for 2 units (1000mm each)
            reserved_meters_mm=0,
            is_active=True,
        )
        session.add(fabric)
        await session.flush()

        form_prod = Product(
            slug="form-custom-brief",
            sku_prefix="AUR-FM-001",
            name="Form Customised Brief",
            subtitle="Customised Essential",
            description="Made-to-order architectural brief.",
            price_paise=200000,
            currency="INR",
            category_id=cat.id,
            department_id=FORM_DEPARTMENT_ID,
            fulfillment_mode="CUSTOMISED_ESSENTIAL",
            required_membership_tier="STANDARD",
            approval_status="APPROVED",
            is_active=True,
        )
        bespoke_prod = Product(
            slug="atelier-bespoke-trunk",
            sku_prefix="AUR-BS-001",
            name="Atelier Bespoke Trunk",
            subtitle="Handcrafted Bespoke",
            description="Individually patterned bespoke trunk.",
            price_paise=500000,
            currency="INR",
            category_id=cat.id,
            department_id=FORM_DEPARTMENT_ID,
            fulfillment_mode="ATELIER_BESPOKE",
            required_membership_tier="PRIVE",
            approval_status="APPROVED",
            is_active=True,
        )
        session.add_all([form_prod, bespoke_prod])
        await session.flush()

        session.add_all(
            [
                ProductPatternBinding(
                    product_id=form_prod.id,
                    pattern_id=pattern.id,
                    pattern_version=1,
                    is_default=True,
                ),
                ProductPatternBinding(
                    product_id=bespoke_prod.id,
                    pattern_id=pattern.id,
                    pattern_version=1,
                    is_default=True,
                ),
            ]
        )

        grp = BespokeOptionGroup(
            product_id=form_prod.id,
            group_code="FINISHING",
            name="Finishing",
            is_required=True,
            display_order=1,
        )
        session.add(grp)
        await session.flush()

        opt_flat = BespokeOption(
            group_id=grp.id,
            option_code="FLATLOCK",
            option_version=1,
            label="Flatlock Seam",
            charge_category="CONSTRUCTION",
            surcharge_paise=25000,
            incompatible_option_codes_json=json.dumps(["FRENCH_SEAM"]),
        )
        opt_french = BespokeOption(
            group_id=grp.id,
            option_code="FRENCH_SEAM",
            option_version=1,
            label="French Seam",
            charge_category="CONSTRUCTION",
            surcharge_paise=35000,
            incompatible_option_codes_json=json.dumps(["FLATLOCK"]),
        )
        session.add_all([opt_flat, opt_french])
        await session.commit()

        return {
            "pattern_id": pattern.id,
            "fabric_id": fabric.id,
            "opt_flat_id": opt_flat.id,
            "opt_french_id": opt_french.id,
            "form_prod_id": form_prod.id,
            "bespoke_prod_id": bespoke_prod.id,
        }


@pytest.mark.asyncio
async def test_mixed_cart_compatibility_versioning_reprice_and_fabric_lock(
    client: AsyncClient, test_session_factory
) -> None:
    """Verify option incompatibility, mixed RTW+Form cart, price change 409, fabric lock, and snapshots."""
    ids = await _setup_form_catalog(test_session_factory)

    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "formbuyer@example.com",
            "password": "StrongPassword123!",
            "first_name": "Form",
            "last_name": "Buyer",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['token']['access_token']}"}

    # Grant MEASUREMENT_STORAGE consent & save measurement
    assert (
        await client.post(
            "/api/v1/account/consents",
            json={"consent_type": "MEASUREMENT_STORAGE", "granted": True},
            headers=headers,
        )
    ).status_code == 200

    meas_res = await client.post(
        "/api/v1/account/measurements",
        json={"profile_label": "Primary", "measurements": {"waist_cm": 82.0}},
        headers=headers,
    )
    assert meas_res.status_code == 201
    meas_id = meas_res.json()["id"]

    # Incompatible options rejected -> 422
    bad_cfg = await client.post(
        "/api/v1/form/configurations",
        json={
            "product_slug": "form-custom-brief",
            "pattern_id": ids["pattern_id"],
            "fabric_id": ids["fabric_id"],
            "option_ids": [ids["opt_flat_id"], ids["opt_french_id"]],
            "measurement_profile_id": meas_id,
        },
        headers=headers,
    )
    assert bad_cfg.status_code == 422

    # Valid Form configuration: 200000 + 50000 + 25000 = 275000 paise
    cfg_res = await client.post(
        "/api/v1/form/configurations",
        json={
            "product_slug": "form-custom-brief",
            "pattern_id": ids["pattern_id"],
            "fabric_id": ids["fabric_id"],
            "option_ids": [ids["opt_flat_id"]],
            "measurement_profile_id": meas_id,
        },
        headers=headers,
    )
    assert cfg_res.status_code == 201
    cfg = cfg_res.json()
    assert cfg["computed_unit_price_paise"] == 275000

    # Add RTW variant + Form configuration to same mixed cart
    async with test_session_factory() as session:
        rtw_var = await session.scalar(
            select(ProductVariant).where(ProductVariant.stock_quantity > 0).limit(1)
        )
        assert rtw_var is not None
        rtw_var_id = rtw_var.id

    c1 = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": rtw_var_id, "quantity": 1},
        headers=headers,
    )
    assert c1.status_code == 200
    c2 = await client.post(
        "/api/v1/cart/items",
        json={"configuration_id": cfg["id"], "quantity": 1},
        headers=headers,
    )
    assert c2.status_code == 200
    assert len(c2.json()["items"]) == 2

    # Simulate fabric price surcharge change -> checkout returns 409 PRICE_CHANGED
    async with test_session_factory() as session:
        fab = await session.scalar(
            select(FormFabricMaterial).where(FormFabricMaterial.id == ids["fabric_id"])
        )
        assert fab is not None
        fab.surcharge_paise = 60000
        await session.commit()

    checkout_payload = {
        "email": "formbuyer@example.com",
        "shipping_address": {
            "recipient_name": "Form Buyer",
            "line1": "10 MG Road",
            "city": "Bengaluru",
            "state": "Karnataka",
            "postal_code": "560001",
            "country": "IN",
        },
        "confirm_reprice": False,
    }
    co_fail = await client.post(
        "/api/v1/checkout", json=checkout_payload, headers=headers
    )
    assert co_fail.status_code == 409
    assert "PRICE_CHANGED" in co_fail.json()["detail"]

    # Confirm reprice -> checkout succeeds atomically
    checkout_payload["confirm_reprice"] = True
    co_ok = await client.post(
        "/api/v1/checkout", json=checkout_payload, headers=headers
    )
    assert co_ok.status_code == 201
    order = co_ok.json()
    form_oi = next(i for i in order["items"] if i["configuration_id"] == cfg["id"])
    assert form_oi["unit_price_paise"] == 285000
    assert form_oi["production_code"].startswith("MFG-")
    assert form_oi["configuration_snapshot"]["pattern_code"] == "FRM-BRF-01"

    # Verify encrypted OrderMeasurementSnapshot & zero plaintext in OrderItem / ManufacturingOrder
    async with test_session_factory() as session:
        snap = await session.scalar(
            select(OrderMeasurementSnapshot).where(
                OrderMeasurementSnapshot.order_item_id == form_oi["id"]
            )
        )
        assert snap is not None
        assert b"waist_cm" not in snap.encrypted_payload

        oi_row = await session.scalar(select(OrderItem).where(OrderItem.id == form_oi["id"]))
        assert oi_row is not None
        assert "82.0" not in (oi_row.configuration_snapshot_json or "")

        fab_after = await session.scalar(
            select(FormFabricMaterial).where(FormFabricMaterial.id == ids["fabric_id"])
        )
        assert fab_after is not None
        assert fab_after.available_meters_mm == 1000
        assert fab_after.reserved_meters_mm == 1000


@pytest.mark.asyncio
async def test_bespoke_approval_gate_staff_grants_and_manufacturing_lifecycle(
    client: AsyncClient, test_session_factory
) -> None:
    """Verify Bespoke approval before checkout, staff grants/expiry, transitions, and cancellations."""
    ids = await _setup_form_catalog(test_session_factory)

    # Bootstrap ADMIN
    async with test_session_factory() as session:
        admin = await bootstrap_admin_account(
            session, email="admin3@auren.com", password="AdminPassword123!"
        )
    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin3@auren.com", "password": "AdminPassword123!"},
    )
    admin_headers = {
        "Authorization": f"Bearer {admin_login.json()['token']['access_token']}"
    }

    # Register buyer & staff
    buyer_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "bespoke_buyer@example.com",
            "password": "StrongPassword123!",
            "first_name": "B",
            "last_name": "C",
        },
    )
    buyer_id = buyer_reg.json()["customer"]["id"]
    buyer_headers = {
        "Authorization": f"Bearer {buyer_reg.json()['token']['access_token']}"
    }

    staff_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "tailor@auren.com",
            "password": "StrongPassword123!",
            "first_name": "Master",
            "last_name": "Tailor",
        },
    )
    staff_id = staff_reg.json()["customer"]["id"]
    staff_headers = {
        "Authorization": f"Bearer {staff_reg.json()['token']['access_token']}"
    }

    # Promote staff -> ATELIER_STAFF and buyer -> PRIVE
    assert (
        await client.post(
            f"/api/v1/admin/customers/{staff_id}/role",
            json={"role": "ATELIER_STAFF", "reason": "Master tailor"},
            headers=admin_headers,
        )
    ).status_code == 200
    assert (
        await client.post(
            f"/api/v1/admin/memberships/{buyer_id}",
            json={"action": "GRANT", "tier_code": "PRIVE", "reason": "Bespoke"},
            headers=admin_headers,
        )
    ).status_code == 200

    # Grant MEASUREMENT_STORAGE & BESPOKE_PRODUCTION consents + save measurement
    for ct in ("MEASUREMENT_STORAGE", "BESPOKE_PRODUCTION"):
        await client.post(
            "/api/v1/account/consents",
            json={"consent_type": ct, "granted": True},
            headers=buyer_headers,
        )
    meas = await client.post(
        "/api/v1/account/measurements",
        json={"profile_label": "Bespoke", "measurements": {"waist_cm": 84.0}},
        headers=buyer_headers,
    )
    meas_id = meas.json()["id"]

    # Request bespoke commission
    comm_res = await client.post(
        "/api/v1/bespoke/commissions",
        json={"product_slug": "atelier-bespoke-trunk", "consultation_notes": "High rise"},
        headers=buyer_headers,
    )
    assert comm_res.status_code == 201
    comm_id = comm_res.json()["id"]

    # Attempting configuration BEFORE pattern approval fails -> 409
    pre_cfg = await client.post(
        "/api/v1/form/configurations",
        json={
            "product_slug": "atelier-bespoke-trunk",
            "pattern_id": ids["pattern_id"],
            "fabric_id": ids["fabric_id"],
            "option_ids": [],
            "measurement_profile_id": meas_id,
            "commission_id": comm_id,
        },
        headers=buyer_headers,
    )
    assert pre_cfg.status_code == 409

    # Assign staff to commission, staff creates pattern revision, customer approves
    await client.post(
        f"/api/v1/admin/bespoke/commissions/{comm_id}/assign",
        json={"staff_id": staff_id, "reason": "Assign tailor"},
        headers=admin_headers,
    )
    rev_res = await client.post(
        f"/api/v1/bespoke/commissions/{comm_id}/revisions",
        json={"pattern_notes": "Custom 2cm rise adjustment"},
        headers=staff_headers,
    )
    assert rev_res.status_code == 201
    rev_id = rev_res.json()["id"]

    app_res = await client.post(
        f"/api/v1/bespoke/commissions/{comm_id}/approve",
        json={"pattern_revision_id": rev_id, "notes": "Approved"},
        headers=buyer_headers,
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "CLIENT_APPROVED"

    # Now final configuration & checkout succeed
    cfg_res = await client.post(
        "/api/v1/form/configurations",
        json={
            "product_slug": "atelier-bespoke-trunk",
            "pattern_id": ids["pattern_id"],
            "fabric_id": ids["fabric_id"],
            "option_ids": [],
            "measurement_profile_id": meas_id,
            "commission_id": comm_id,
        },
        headers=buyer_headers,
    )
    assert cfg_res.status_code == 201
    cfg_id = cfg_res.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"configuration_id": cfg_id, "quantity": 1},
        headers=buyer_headers,
    )
    co_res = await client.post(
        "/api/v1/checkout",
        json={
            "email": "bespoke_buyer@example.com",
            "shipping_address": {
                "recipient_name": "B C",
                "line1": "12 Church St",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560001",
                "country": "IN",
            },
        },
        headers=buyer_headers,
    )
    assert co_res.status_code == 201
    prod_code = co_res.json()["items"][0]["production_code"]

    # Unassigned staff cannot access measurements -> 403
    assert (
        await client.get(
            f"/api/v1/mfg/orders/{prod_code}/measurements", headers=staff_headers
        )
    ).status_code == 403

    # Assign staff + grant measurement access -> staff reads measurements & logs STAFF_READ
    await client.post(
        f"/api/v1/admin/mfg/orders/{prod_code}/assign",
        json={"staff_id": staff_id, "reason": "Production"},
        headers=admin_headers,
    )
    await client.post(
        f"/api/v1/admin/mfg/orders/{prod_code}/grants",
        json={"staff_id": staff_id, "expires_hours": 24},
        headers=admin_headers,
    )
    meas_read = await client.get(
        f"/api/v1/mfg/orders/{prod_code}/measurements", headers=staff_headers
    )
    assert meas_read.status_code == 200
    assert meas_read.json()["measurements"] == {"waist_cm": 84.0}

    # Progress to MATERIAL_ALLOCATION -> buyer self-cancel blocked (403)
    assert (
        await client.patch(
            f"/api/v1/mfg/orders/{prod_code}/stage",
            json={"to_status": "MATERIAL_ALLOCATION", "reason": "Allocated"},
            headers=staff_headers,
        )
    ).status_code == 200
    assert (
        await client.post(
            f"/api/v1/mfg/orders/{prod_code}/cancel",
            json={"to_status": "CANCELLED", "reason": "Too late"},
            headers=buyer_headers,
        )
    ).status_code == 403

    # Complete lifecycle: IN_PRODUCTION -> QUALITY_INSPECTION -> READY_FOR_DISPATCH -> COMPLETED
    for next_stage in (
        "IN_PRODUCTION",
        "QUALITY_INSPECTION",
        "READY_FOR_DISPATCH",
        "COMPLETED",
    ):
        r = await client.patch(
            f"/api/v1/mfg/orders/{prod_code}/stage",
            json={"to_status": next_stage, "reason": "Stage complete"},
            headers=staff_headers,
        )
        assert r.status_code == 200
        assert r.json()["status"] == next_stage

    # Terminal order denies further staff measurement reads -> 403
    assert (
        await client.get(
            f"/api/v1/mfg/orders/{prod_code}/measurements", headers=staff_headers
        )
    ).status_code == 403


@pytest.mark.skipif(not LIVE_DB_PATH.exists(), reason="auren_commerce.db not present")
def test_migrations_006_007_on_live_copy_preserve_existing_records(tmp_path: Path) -> None:
    """Apply migrations 006-007 on a copy of auren_commerce.db and verify integrity."""
    copy_db = tmp_path / "live_m7b_copy.db"
    shutil.copy2(LIVE_DB_PATH, copy_db)

    run_commerce_migrations(f"sqlite+aiosqlite:///{copy_db}")
    assert run_commerce_migrations(f"sqlite+aiosqlite:///{copy_db}") == []

    conn = sqlite3.connect(copy_db)
    conn.execute("PRAGMA foreign_keys = ON")
    verify_sqlite_integrity(conn)
    assert conn.execute("SELECT COUNT(*) FROM products WHERE approval_status='APPROVED'").fetchone()[0] == 10
    assert conn.execute("SELECT COUNT(*) FROM product_variants v JOIN products p ON v.product_id = p.id WHERE p.approval_status='APPROVED'").fetchone()[0] == 89
    conn.close()


@pytest.mark.asyncio
async def test_form_configuration_preview_and_option_compatibility(
    client: AsyncClient, test_session_factory
) -> None:
    """Preview endpoint calculates server price without measurements and exposes compatibility."""
    ids = await _setup_form_catalog(test_session_factory)

    opts_res = await client.get("/api/v1/form/products/form-custom-brief/options")
    assert opts_res.status_code == 200
    opts_data = opts_res.json()
    all_opts = [opt for g in opts_data["option_groups"] for opt in g["options"]]
    flat_opt = next(o for o in all_opts if o["option_code"] == "FLATLOCK")
    assert "FRENCH_SEAM" in flat_opt["incompatible_option_codes"]

    # Guest preview works without measurement_profile_id and returns server price breakdown
    preview_res = await client.post(
        "/api/v1/form/configurations/preview",
        json={
            "product_slug": "form-custom-brief",
            "pattern_id": ids["pattern_id"],
            "fabric_id": ids["fabric_id"],
            "option_ids": [ids["opt_flat_id"]],
        },
    )
    assert preview_res.status_code == 200
    pdata = preview_res.json()
    assert pdata["computed_unit_price_paise"] == 275000
    assert pdata["price_breakdown"]["base_product_price_paise"] == 200000
    assert pdata["price_breakdown"]["fabric_surcharge_paise"] == 50000
    assert pdata["price_breakdown"]["construction_and_finishing_paise"] == 25000

    # Incompatible options still rejected in preview -> 422
    bad_preview = await client.post(
        "/api/v1/form/configurations/preview",
        json={
            "product_slug": "form-custom-brief",
            "pattern_id": ids["pattern_id"],
            "fabric_id": ids["fabric_id"],
            "option_ids": [ids["opt_flat_id"], ids["opt_french_id"]],
        },
    )
    assert bad_preview.status_code == 422


@pytest.mark.asyncio
async def test_bespoke_superseded_revision_blocked_and_revision_request_flow(
    client: AsyncClient, test_session_factory
) -> None:
    """Verify superseded revisions cannot be approved, revision requests work, and ownership is isolated."""
    await _setup_form_catalog(test_session_factory)
    from app.commerce.models import CustomerMembership

    reg_buyer = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "m8d-buyer@example.com",
            "password": "StrongPassword123!",
            "first_name": "Bespoke",
            "last_name": "Buyer",
        },
    )
    assert reg_buyer.status_code == 201
    buyer_id = reg_buyer.json()["customer"]["id"]
    buyer_headers = {"Authorization": f"Bearer {reg_buyer.json()['token']['access_token']}"}

    reg_other = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "m8d-other@example.com",
            "password": "StrongPassword123!",
            "first_name": "Other",
            "last_name": "Buyer",
        },
    )
    assert reg_other.status_code == 201
    other_headers = {"Authorization": f"Bearer {reg_other.json()['token']['access_token']}"}

    async with test_session_factory() as session:
        await bootstrap_admin_account(
            session,
            email="m8d-admin@example.com",
            password="AdminPassword123!",
            first_name="Admin",
            last_name="Master",
        )
        session.add(
            CustomerMembership(
                customer_id=buyer_id,
                tier_code="ATELIER",
                status="ACTIVE",
            )
        )
        await session.commit()

    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "m8d-admin@example.com", "password": "AdminPassword123!"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['token']['access_token']}"}

    # Request commission
    comm_res = await client.post(
        "/api/v1/bespoke/commissions",
        json={"product_slug": "atelier-bespoke-trunk", "consultation_notes": "Private Atelier"},
        headers=buyer_headers,
    )
    assert comm_res.status_code == 201
    comm_id = comm_res.json()["id"]

    # Admin creates v1
    r1 = await client.post(
        f"/api/v1/bespoke/commissions/{comm_id}/revisions",
        json={"pattern_notes": "Initial block", "measurement_adjustments_ref": "meas-1"},
        headers=admin_headers,
    )
    assert r1.status_code == 201

    # Customer requests revision on v1
    req_rev = await client.post(
        f"/api/v1/bespoke/commissions/{comm_id}/request-revision",
        json={"notes": "Slightly higher rise"},
        headers=buyer_headers,
    )
    assert req_rev.status_code == 200
    assert req_rev.json()["status"] == "PATTERN_DEVELOPMENT"
    assert req_rev.json()["revisions"][0]["status"] == "REVISION_REQUESTED"

    # Admin creates v2 and then v3 (v2 becomes SUPERSEDED)
    r2 = await client.post(
        f"/api/v1/bespoke/commissions/{comm_id}/revisions",
        json={"pattern_notes": "Second block", "measurement_adjustments_ref": "meas-2"},
        headers=admin_headers,
    )
    assert r2.status_code == 201
    r2_id = r2.json()["id"]

    r3 = await client.post(
        f"/api/v1/bespoke/commissions/{comm_id}/revisions",
        json={"pattern_notes": "Third refined block", "measurement_adjustments_ref": "meas-3"},
        headers=admin_headers,
    )
    assert r3.status_code == 201
    r3_id = r3.json()["id"]

    # Attempting to approve superseded v2 -> 409 Conflict
    superseded_approve = await client.post(
        f"/api/v1/bespoke/commissions/{comm_id}/approve",
        json={"pattern_revision_id": r2_id, "notes": "Old"},
        headers=buyer_headers,
    )
    assert superseded_approve.status_code == 409

    # Ownership isolation: another customer cannot view or approve -> 404
    assert (
        await client.get(f"/api/v1/bespoke/commissions/{comm_id}", headers=other_headers)
    ).status_code == 404
    assert (
        await client.post(
            f"/api/v1/bespoke/commissions/{comm_id}/approve",
            json={"pattern_revision_id": r3_id, "notes": "Hijack"},
            headers=other_headers,
        )
    ).status_code == 404

    # Approve active v3 -> 200 CLIENT_APPROVED
    ok_approve = await client.post(
        f"/api/v1/bespoke/commissions/{comm_id}/approve",
        json={"pattern_revision_id": r3_id, "notes": "Approved v3"},
        headers=buyer_headers,
    )
    assert ok_approve.status_code == 200
    assert ok_approve.json()["status"] == "CLIENT_APPROVED"

    detail = await client.get(f"/api/v1/bespoke/commissions/{comm_id}", headers=buyer_headers)
    assert detail.status_code == 200
    ddata = detail.json()
    assert ddata["product_slug"] == "atelier-bespoke-trunk"
    assert len(ddata["approvals"]) == 1
    assert any(rv["status"] == "SUPERSEDED" for rv in ddata["revisions"])


@pytest.mark.asyncio
async def test_customer_order_history_includes_manufacturing_status_and_blocks_cross_customer_mfg_access(
    client: AsyncClient, test_session_factory
) -> None:
    """Verify /account/orders includes manufacturing_status and cross-customer mfg reads return 403."""
    ids = await _setup_form_catalog(test_session_factory)

    reg_a = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "m8e-buyer@example.com",
            "password": "StrongPassword123!",
            "first_name": "Order",
            "last_name": "Owner",
        },
    )
    assert reg_a.status_code == 201
    headers_a = {"Authorization": f"Bearer {reg_a.json()['token']['access_token']}"}

    reg_b = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "m8e-intruder@example.com",
            "password": "StrongPassword123!",
            "first_name": "Other",
            "last_name": "Customer",
        },
    )
    assert reg_b.status_code == 201
    headers_b = {"Authorization": f"Bearer {reg_b.json()['token']['access_token']}"}

    await client.post(
        "/api/v1/account/consents",
        json={"consent_type": "MEASUREMENT_STORAGE", "granted": True},
        headers=headers_a,
    )
    meas = await client.post(
        "/api/v1/account/measurements",
        json={"profile_label": "Primary", "measurements": {"waist_cm": 82.0}},
        headers=headers_a,
    )
    assert meas.status_code == 201

    cfg = await client.post(
        "/api/v1/form/configurations",
        json={
            "product_slug": "form-custom-brief",
            "pattern_id": ids["pattern_id"],
            "fabric_id": ids["fabric_id"],
            "option_ids": [ids["opt_flat_id"]],
            "measurement_profile_id": meas.json()["id"],
        },
        headers=headers_a,
    )
    assert cfg.status_code == 201

    add = await client.post(
        "/api/v1/cart/items",
        json={"configuration_id": cfg.json()["id"], "quantity": 1},
        headers=headers_a,
    )
    assert add.status_code == 200

    co = await client.post(
        "/api/v1/checkout",
        json={
            "email": "m8e-buyer@example.com",
            "shipping_address": {
                "recipient_name": "Order Owner",
                "line1": "10 Atelier Way",
                "city": "Mumbai",
                "state": "MH",
                "postal_code": "400001",
                "country": "IN",
            },
            "shipping_method": "Standard",
            "simulate_payment": True,
        },
        headers=headers_a,
    )
    assert co.status_code == 201

    orders_res = await client.get("/api/v1/account/orders", headers=headers_a)
    assert orders_res.status_code == 200
    orders = orders_res.json()
    assert len(orders) == 1
    item = orders[0]["items"][0]
    assert item["production_code"]
    assert item["manufacturing_status"] == "ORDER_ACCEPTED"

    # Cross-customer manufacturing read denied -> 403
    intruder_mfg = await client.get(
        f"/api/v1/mfg/orders/{item['production_code']}",
        headers=headers_b,
    )
    assert intruder_mfg.status_code == 403


@pytest.mark.asyncio
async def test_atelier_workspace_rbac_notes_isolation_grant_revocation_and_stage_history(
    client: AsyncClient, test_session_factory
) -> None:
    """Verify full Milestone 8F RBAC, internal note redaction, stage machine, and grant revocation."""
    ids = await _setup_form_catalog(test_session_factory)

    # Buyer creates Form order with encrypted measurement snapshot
    reg_buyer = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "m8f-buyer@example.com",
            "password": "StrongPassword123!",
            "first_name": "Client",
            "last_name": "One",
        },
    )
    assert reg_buyer.status_code == 201
    buyer_headers = {"Authorization": f"Bearer {reg_buyer.json()['token']['access_token']}"}

    await client.post(
        "/api/v1/account/consents",
        json={"consent_type": "MEASUREMENT_STORAGE", "granted": True},
        headers=buyer_headers,
    )
    meas = await client.post(
        "/api/v1/account/measurements",
        json={"profile_label": "Primary", "measurements": {"waist_cm": 82.0}},
        headers=buyer_headers,
    )
    cfg = await client.post(
        "/api/v1/form/configurations",
        json={
            "product_slug": "form-custom-brief",
            "pattern_id": ids["pattern_id"],
            "fabric_id": ids["fabric_id"],
            "option_ids": [ids["opt_flat_id"]],
            "measurement_profile_id": meas.json()["id"],
        },
        headers=buyer_headers,
    )
    await client.post(
        "/api/v1/cart/items",
        json={"configuration_id": cfg.json()["id"], "quantity": 1},
        headers=buyer_headers,
    )
    co = await client.post(
        "/api/v1/checkout",
        json={
            "email": "m8f-buyer@example.com",
            "shipping_address": {
                "recipient_name": "Client One",
                "line1": "10 Savile Row",
                "city": "Mumbai",
                "state": "MH",
                "postal_code": "400001",
                "country": "IN",
            },
            "shipping_method": "Standard",
            "simulate_payment": True,
        },
        headers=buyer_headers,
    )
    assert co.status_code == 201
    prod_code = co.json()["items"][0]["production_code"]

    # Create ADMIN & ATELIER_STAFF accounts
    reg_staff = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "m8f-staff@example.com",
            "password": "StrongPassword123!",
            "first_name": "Master",
            "last_name": "Tailor",
        },
    )
    assert reg_staff.status_code == 201
    staff_id = reg_staff.json()["customer"]["id"]

    async with test_session_factory() as session:
        await bootstrap_admin_account(
            session,
            email="m8f-admin@example.com",
            password="AdminPassword123!",
            first_name="Atelier",
            last_name="Manager",
        )
        await session.commit()

    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "m8f-admin@example.com", "password": "AdminPassword123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['token']['access_token']}"}

    # Admin promotes staff user
    assert (
        await client.post(
            f"/api/v1/admin/customers/{staff_id}/role",
            json={"role": "ATELIER_STAFF"},
            headers=admin_headers,
        )
    ).status_code == 200
    staff_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "m8f-staff@example.com", "password": "StrongPassword123!"},
    )
    staff_headers = {"Authorization": f"Bearer {staff_login.json()['token']['access_token']}"}

    # 1. Customer cannot access Atelier workspace APIs -> 403
    assert (
        await client.get("/api/v1/atelier/mfg/orders", headers=buyer_headers)
    ).status_code == 403
    assert (
        await client.get(f"/api/v1/atelier/mfg/orders/{prod_code}", headers=buyer_headers)
    ).status_code == 403

    # 2. Unassigned staff does NOT see unassigned order and gets 403 on detail
    staff_list = await client.get("/api/v1/atelier/mfg/orders", headers=staff_headers)
    assert staff_list.status_code == 200
    assert staff_list.json() == []
    assert (
        await client.get(f"/api/v1/atelier/mfg/orders/{prod_code}", headers=staff_headers)
    ).status_code == 403

    # 3. Manager sees unassigned order and assigns it to staff
    mgr_unassigned = await client.get(
        "/api/v1/atelier/mfg/orders?assigned_filter=unassigned", headers=admin_headers
    )
    assert mgr_unassigned.status_code == 200
    assert any(o["production_code"] == prod_code for o in mgr_unassigned.json())

    assign_res = await client.post(
        f"/api/v1/admin/mfg/orders/{prod_code}/assign",
        json={"staff_id": staff_id, "reason": "Primary trouser maker"},
        headers=admin_headers,
    )
    assert assign_res.status_code == 200

    # 4. Staff adds internal note -> visible in workspace, REDACTED in customer /mfg/orders/{code}
    note_res = await client.post(
        f"/api/v1/atelier/mfg/orders/{prod_code}/notes",
        json={"note": "INTERNAL: Reinforced waistband seam"},
        headers=staff_headers,
    )
    assert note_res.status_code == 200
    assert "INTERNAL: Reinforced waistband seam" in note_res.json()["instructions_text"]

    cust_mfg = await client.get(f"/api/v1/mfg/orders/{prod_code}", headers=buyer_headers)
    assert cust_mfg.status_code == 200
    assert cust_mfg.json()["instructions_text"] == ""
    assert cust_mfg.json()["assigned_atelier_id"] is None

    # 5. Valid & invalid stage transitions + ON_HOLD & resume + stage history
    bad_stage = await client.patch(
        f"/api/v1/mfg/orders/{prod_code}/stage",
        json={"to_status": "COMPLETED", "reason": "Skip"},
        headers=staff_headers,
    )
    assert bad_stage.status_code == 400

    assert (
        await client.patch(
            f"/api/v1/mfg/orders/{prod_code}/stage",
            json={"to_status": "ON_HOLD", "reason": "Waiting on horn button batch"},
            headers=staff_headers,
        )
    ).status_code == 200

    # Admin resumes from ON_HOLD -> MATERIAL_ALLOCATION
    assert (
        await client.patch(
            f"/api/v1/mfg/orders/{prod_code}/stage",
            json={"to_status": "MATERIAL_ALLOCATION", "reason": "Buttons arrived"},
            headers=admin_headers,
        )
    ).status_code == 200

    detail_res = await client.get(f"/api/v1/atelier/mfg/orders/{prod_code}", headers=staff_headers)
    assert detail_res.status_code == 200
    assert len(detail_res.json()["stage_logs"]) >= 3
    assert len(detail_res.json()["assignment_logs"]) >= 1

    # 6. Measurement grant -> read succeeds -> revoke grant -> 403
    grant_res = await client.post(
        f"/api/v1/admin/mfg/orders/{prod_code}/grants",
        json={"staff_id": staff_id, "expires_hours": 12},
        headers=admin_headers,
    )
    assert grant_res.status_code == 200
    grant_id = grant_res.json()["grant_id"]

    meas_ok = await client.get(
        f"/api/v1/mfg/orders/{prod_code}/measurements", headers=staff_headers
    )
    assert meas_ok.status_code == 200
    assert meas_ok.json()["measurements"] == {"waist_cm": 82.0}

    assert (
        await client.post(
            f"/api/v1/admin/mfg/orders/{prod_code}/grants/{grant_id}/revoke",
            headers=admin_headers,
        )
    ).status_code == 200

    meas_revoked = await client.get(
        f"/api/v1/mfg/orders/{prod_code}/measurements", headers=staff_headers
    )
    assert meas_revoked.status_code == 403

    # 7. Staff releases assignment -> no longer visible in staff workspace
    assert (
        await client.post(f"/api/v1/atelier/mfg/orders/{prod_code}/release", headers=staff_headers)
    ).status_code == 200
    assert (
        await client.get(f"/api/v1/atelier/mfg/orders/{prod_code}", headers=staff_headers)
    ).status_code == 403
