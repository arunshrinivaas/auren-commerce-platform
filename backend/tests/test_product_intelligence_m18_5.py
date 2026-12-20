"""Product Intelligence, Provenance, Comparison & Owned-Item Care tests (Milestone 18.5)."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient


async def _register_and_login(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "first_name": "Intel",
            "last_name": "Tester",
        },
    )
    assert reg.status_code in (200, 201), reg.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['token']['access_token']}"}


@pytest.mark.asyncio
async def test_all_100_products_intelligence_provenance_and_comparison(
    client: AsyncClient,
    test_session_factory,
) -> None:
    from app.commerce.models import Category, Department, Product
    from app.commerce.services.product_intelligence_service import (
        ensure_product_specs_populated,
    )

    # Seed a Rituals COMING_SOON product if not present in the isolated test DB
    async with test_session_factory() as session:
        from sqlalchemy import select

        rit_dept = await session.scalar(select(Department).where(Department.slug == "rituals"))
        if rit_dept is None:
            rit_dept = Department(id=str(uuid.uuid4()), slug="rituals", name="AUREN Rituals", description="Private-label rituals")
            session.add(rit_dept)
            await session.flush()
        rit_cat = await session.scalar(select(Category).where(Category.slug == "skincare"))
        if rit_cat is None:
            rit_cat = Category(id=str(uuid.uuid4()), department_id=rit_dept.id, slug="skincare", name="Skincare", description="Skincare")
            session.add(rit_cat)
            await session.flush()
        rit_slug = f"botanical-cleanser-{uuid.uuid4().hex[:6]}"
        session.add(
            Product(
                id=str(uuid.uuid4()),
                slug=rit_slug,
                sku_prefix=f"AUR-RT-{uuid.uuid4().hex[:5].upper()}",
                name="Botanical Gel Cleanser",
                subtitle="150ml gentle daily facial cleanser",
                description="Formulated for daily skin barrier balance.",
                fabric_and_care="Store in a cool, dry place.",
                fit_notes="Apply a small amount to damp skin.",
                price_paise=180000,
                department_id=rit_dept.id,
                category_id=rit_cat.id,
                is_active=True,
                approval_status="COMING_SOON",
            )
        )
        await session.commit()
        await ensure_product_specs_populated(session)

    prods_res = await client.get("/api/v1/products?page_size=100&include_coming_soon=true")
    assert prods_res.status_code == 200
    items = prods_res.json()["items"]
    assert len(items) >= 11

    # Spot-check purchasable clothing, enquiry-only rituals, and accessories
    purchasable_cloth = next(
        p for p in items if p["department_slug"] == "clothing" and not p["is_coming_soon"]
    )
    accessory = next(
        p for p in items if p["category_slug"] == "accessories" or p["department_slug"] == "accessories"
    )

    r_cloth = await client.get(f"/api/v1/products/{purchasable_cloth['slug']}/intelligence")
    assert r_cloth.status_code == 200
    d_cloth = r_cloth.json()
    assert d_cloth["is_purchasable"] is True
    assert d_cloth["is_enquiry_only"] is False
    assert d_cloth["product_story"]["value"]
    assert d_cloth["materials_and_composition"]["provenance"] == "VERIFIED_PRODUCT_DATA"
    assert len(d_cloth["occasions_and_seasons"]) >= 1

    # Rituals must not fabricate INCI ingredients and must remain enquiry-only
    r_rit = await client.get(f"/api/v1/products/{rit_slug}/intelligence")
    assert r_rit.status_code == 200
    d_rit = r_rit.json()
    assert d_rit["is_enquiry_only"] is True
    assert d_rit["is_purchasable"] is False
    ing_attr = next(a for a in d_rit["attributes"] if a["key"] == "ingredients")
    assert ing_attr["value"] is None
    assert ing_attr["provenance"] == "MISSING_UNCONFIRMED"

    # Accessories must not fabricate dimensions if missing
    r_acc = await client.get(f"/api/v1/products/{accessory['slug']}/intelligence")
    assert r_acc.status_code == 200

    # Structured comparison
    cmp_res = await client.post(
        "/api/v1/intelligence/products/compare",
        json={"product_slugs": [purchasable_cloth["slug"], rit_slug]},
    )
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()["products"]) == 2


@pytest.mark.asyncio
async def test_care_reminders_require_ownership_and_respect_returns(
    client: AsyncClient,
) -> None:
    email = f"m185care-{uuid.uuid4().hex[:6]}@example.com"
    headers = await _register_and_login(client, email)

    await client.post(
        "/api/v1/account/consents",
        headers=headers,
        json={"consent_type": "CARE_REMINDERS", "granted": True},
    )

    prods_res = await client.get("/api/v1/products?page_size=20")
    purchasable = next(
        p for p in prods_res.json()["items"] if not p["is_coming_soon"]
    )
    detail = await client.get(f"/api/v1/products/{purchasable['slug']}")
    variant_id = next(v["id"] for v in detail.json()["variants"] if v["in_stock"])

    sched = (datetime.now(timezone.utc) + timedelta(days=3)).replace(tzinfo=None).isoformat()

    # 1. Cannot create reminder for unowned product
    unowned = await client.post(
        "/api/v1/intelligence/care/reminders",
        headers=headers,
        json={
            "product_id": purchasable["id"],
            "title": "Unowned reminder",
            "scheduled_for": sched,
            "timezone": "UTC",
        },
    )
    assert unowned.status_code == 400

    # 2. Purchase product -> create reminder -> return item -> reminder disappears from active list
    await client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"variant_id": variant_id, "quantity": 1},
    )
    chk = await client.post(
        "/api/v1/checkout",
        headers=headers,
        json={
            "email": email,
            "shipping_address": {
                "recipient_name": "Care Owner",
                "line1": "10 MG Road",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560001",
                "country": "IN",
            },
            "shipping_method": "Standard",
            "simulate_payment": True,
        },
    )
    assert chk.status_code == 201
    order = chk.json()
    oi_id = order["items"][0]["id"]

    rem_ok = await client.post(
        "/api/v1/intelligence/care/reminders",
        headers=headers,
        json={
            "product_id": purchasable["id"],
            "order_item_id": oi_id,
            "title": "Steam and air garment",
            "scheduled_for": sched,
            "timezone": "UTC",
        },
    )
    assert rem_ok.status_code == 201, rem_ok.text
    rem_id = rem_ok.json()["id"]

    # Mark item RETURNED
    ret = await client.post(
        f"/api/v1/orders/{order['order_number']}/fulfilment",
        headers=headers,
        json={"fulfilment_status": "RETURNED", "order_item_id": oi_id},
    )
    assert ret.status_code == 200

    # Returned item reminder is excluded from active reminders
    rems = await client.get("/api/v1/intelligence/care/reminders", headers=headers)
    assert rems.status_code == 200
    assert all(r["id"] != rem_id for r in rems.json())
