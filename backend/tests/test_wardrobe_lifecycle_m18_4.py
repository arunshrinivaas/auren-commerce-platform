"""Digital Wardrobe, Order Lifecycle & Ownership Intelligence tests (Milestone 18.4)."""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient


async def _register_and_login(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "first_name": "Wardrobe",
            "last_name": "Owner",
        },
    )
    assert reg.status_code in (200, 201), reg.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['token']['access_token']}"}


async def _place_two_item_order(
    client: AsyncClient, headers: dict[str, str] | None, email: str
) -> dict:
    prods = await client.get("/api/v1/products?page_size=50")
    assert prods.status_code == 200
    purchasable = [
        p
        for p in prods.json()["items"]
        if not p.get("is_coming_soon") and p.get("department_slug") == "clothing"
    ]
    assert len(purchasable) >= 2

    # Get variants for first 2 purchasable products
    added = 0
    for p in purchasable:
        detail = await client.get(f"/api/v1/products/{p['slug']}")
        assert detail.status_code == 200
        variants = [v for v in detail.json()["variants"] if v.get("in_stock") and v.get("stock_quantity", 0) > 0]
        if not variants:
            continue
        add_res = await client.post(
            "/api/v1/cart/items",
            headers=headers or {},
            json={"variant_id": variants[0]["id"], "quantity": 1},
        )
        assert add_res.status_code in (200, 201), add_res.text
        added += 1
        if added == 2:
            break
    assert added == 2

    chk = await client.post(
        "/api/v1/checkout",
        headers=headers or {},
        json={
            "email": email,
            "shipping_address": {
                "recipient_name": "Arjun Rao",
                "line1": "14 Lavelle Road",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560001",
                "country": "IN",
            },
            "shipping_method": "Standard",
            "simulate_payment": True,
        },
    )
    assert chk.status_code == 201, chk.text
    return chk.json()


@pytest.mark.asyncio
async def test_order_to_wardrobe_partial_delivery_return_and_duplicate_prevention(
    client: AsyncClient,
) -> None:
    email = f"m184a-{uuid.uuid4().hex[:6]}@example.com"
    headers = await _register_and_login(client, email)
    order = await _place_two_item_order(client, headers, email)
    order_num = order["order_number"]
    item1, item2 = order["items"][0], order["items"][1]

    # 1. Undelivered item CANNOT be added to wardrobe
    assert item1["eligible_for_wardrobe"] is False
    undeliv = await client.post(
        "/api/v1/intelligence/wardrobe/from-order-item",
        headers=headers,
        json={"order_item_id": item1["id"]},
    )
    assert undeliv.status_code == 400

    # 2. Partial delivery: deliver only item1
    part = await client.post(
        f"/api/v1/orders/{order_num}/fulfilment",
        headers=headers,
        json={"fulfilment_status": "DELIVERED", "order_item_id": item1["id"]},
    )
    assert part.status_code == 200, part.text
    d_part = part.json()
    assert d_part["status"] == "PARTIALLY_DELIVERED"
    assert d_part["items"][0]["eligible_for_wardrobe"] is True
    assert d_part["items"][1]["eligible_for_wardrobe"] is False

    # Item 1 succeeds, Item 2 still blocked
    ok1 = await client.post(
        "/api/v1/intelligence/wardrobe/from-order-item",
        headers=headers,
        json={"order_item_id": item1["id"]},
    )
    assert ok1.status_code == 201, ok1.text
    w_id = ok1.json()["id"]
    assert ok1.json()["ownership_status"] == "CONFIRMED"
    assert ok1.json()["is_external"] is False
    assert len(ok1.json()["ownership_history"]) == 1

    still_blocked = await client.post(
        "/api/v1/intelligence/wardrobe/from-order-item",
        headers=headers,
        json={"order_item_id": item2["id"]},
    )
    assert still_blocked.status_code == 400

    # 3. Duplicate prevention: adding item1 again returns existing item without duplicating
    dup = await client.post(
        "/api/v1/intelligence/wardrobe/from-order-item",
        headers=headers,
        json={"order_item_id": item1["id"]},
    )
    assert dup.status_code == 201
    assert dup.json()["id"] == w_id

    # 4. Return lifecycle: returning item1 updates wardrobe ownership_status & removes from active list
    ret = await client.post(
        f"/api/v1/orders/{order_num}/fulfilment",
        headers=headers,
        json={
            "fulfilment_status": "RETURNED",
            "order_item_id": item1["id"],
            "reason": "Customer requested size exchange",
        },
    )
    assert ret.status_code == 200
    assert ret.json()["items"][0]["eligible_for_wardrobe"] is False

    wd_list = await client.get("/api/v1/intelligence/wardrobe/items", headers=headers)
    assert wd_list.status_code == 200
    assert all(it["id"] != w_id for it in wd_list.json()["items"])

    # Context also reflects 0 owned wardrobe items
    ctx = await client.get("/api/v1/intelligence/unified/context", headers=headers)
    assert ctx.status_code == 200
    assert ctx.json()["wardrobe"]["total_items"] == 0


@pytest.mark.asyncio
async def test_guest_order_claim_external_filters_outfits_and_privacy_purge(
    client: AsyncClient,
) -> None:
    # 1. Guest places order & gets receipt_token
    guest_email = f"m184g-{uuid.uuid4().hex[:6]}@example.com"
    guest_headers = {"X-Cart-Session": f"guest-{uuid.uuid4().hex[:8]}"}
    guest_order = await _place_two_item_order(client, guest_headers, guest_email)
    receipt_token = guest_order["receipt_token"]
    assert receipt_token
    g_item_id = guest_order["items"][0]["id"]

    # Transition guest order to DELIVERED using receipt_token header
    deliv = await client.post(
        f"/api/v1/orders/{guest_order['order_number']}/fulfilment",
        headers={"X-Order-Receipt-Token": receipt_token},
        json={"fulfilment_status": "DELIVERED", "order_item_id": g_item_id},
    )
    assert deliv.status_code == 200, deliv.text

    # Customer A logs in and claims guest delivered item using receipt_token
    headers_a = await _register_and_login(
        client, f"m184claim-{uuid.uuid4().hex[:6]}@example.com"
    )
    headers_b = await _register_and_login(
        client, f"m184other-{uuid.uuid4().hex[:6]}@example.com"
    )

    # Wrong token rejected
    bad_claim = await client.post(
        "/api/v1/intelligence/wardrobe/from-order-item",
        headers=headers_b,
        json={"order_item_id": g_item_id, "guest_receipt_token": "wrong-token"},
    )
    assert bad_claim.status_code == 403

    # Rightful token succeeds
    ok_claim = await client.post(
        "/api/v1/intelligence/wardrobe/from-order-item",
        headers=headers_a,
        json={"order_item_id": g_item_id, "guest_receipt_token": receipt_token},
    )
    assert ok_claim.status_code == 201, ok_claim.text

    # 2. Add external clothing + test filters & outfit creation
    ext = await client.post(
        "/api/v1/intelligence/wardrobe/items",
        headers=headers_a,
        json={
            "category": "Trousers",
            "garment_type": "Pleated Wool Trouser",
            "name": "External Charcoal Trouser",
            "dominant_colors": ["Charcoal"],
            "material": "Virgin Wool",
            "material_confirmed": True,
            "style": "Formal",
        },
    )
    assert ext.status_code == 201
    assert ext.json()["is_external"] is True

    by_src = await client.get(
        "/api/v1/intelligence/wardrobe/items?source_type=CUSTOMER_OWNED&material=Wool",
        headers=headers_a,
    )
    assert by_src.status_code == 200
    assert len(by_src.json()["items"]) == 1
    assert by_src.json()["items"][0]["is_external"] is True

    outfit = await client.post(
        "/api/v1/intelligence/wardrobe/outfits",
        headers=headers_a,
        json={
            "name": "Boardroom Pairing",
            "occasion": "Business",
            "wardrobe_item_ids": [ok_claim.json()["id"], ext.json()["id"]],
        },
    )
    assert outfit.status_code == 201

    # 3. Consent revocation & wardrobe purge preserves order history
    rev = await client.post(
        "/api/v1/account/consents",
        headers=headers_a,
        json={"consent_type": "WARDROBE_STORAGE", "granted": False},
    )
    assert rev.status_code == 200

    purge = await client.post("/api/v1/intelligence/wardrobe/purge", headers=headers_a)
    assert purge.status_code == 200
    assert purge.json()["purged_items"] == 2

    # Guest order remains intact
    chk_order = await client.get(
        f"/api/v1/orders/{guest_order['order_number']}",
        headers={"X-Order-Receipt-Token": receipt_token},
    )
    assert chk_order.status_code == 200
