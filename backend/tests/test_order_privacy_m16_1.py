"""Security regression tests for order privacy & ownership (Milestone 16.1)."""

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
            "first_name": "Test",
            "last_name": "Buyer",
        },
    )
    assert reg.status_code in (200, 201), reg.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["token"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def _place_sample_order(
    client: AsyncClient, *, headers: dict[str, str] | None = None, email: str = "buyer@example.com"
) -> dict:
    prod = await client.get("/api/v1/products/boxy-poplin-overshirt")
    assert prod.status_code == 200
    variant_id = next(v["id"] for v in prod.json()["variants"] if v["stock_quantity"] > 0)
    cart_res = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_id, "quantity": 1},
        headers=headers or {},
    )
    assert cart_res.status_code == 200
    cart_headers = dict(headers or {})
    if "X-Cart-Session" in cart_res.headers:
        cart_headers["X-Cart-Session"] = cart_res.headers["X-Cart-Session"]

    chk = await client.post(
        "/api/v1/checkout",
        headers=cart_headers,
        json={
            "email": email,
            "shipping_address": {
                "recipient_name": "Test Buyer",
                "line1": "12 MG Road",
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
async def test_order_privacy_customer_and_guest_isolation(client: AsyncClient) -> None:
    headers_a = await _register_and_login(client, f"a-{uuid.uuid4().hex[:6]}@example.com")
    headers_b = await _register_and_login(client, f"b-{uuid.uuid4().hex[:6]}@example.com")

    order_a = await _place_sample_order(client, headers=headers_a, email="a@example.com")
    order_num_a = order_a["order_number"]

    # 1. Customer A can access their own order
    own_res = await client.get(f"/api/v1/orders/{order_num_a}", headers=headers_a)
    assert own_res.status_code == 200
    assert own_res.json()["order_number"] == order_num_a
    assert own_res.json()["receipt_token"] is None

    # 2. Customer B cannot access Customer A's order (404 without leaking existence)
    other_res = await client.get(f"/api/v1/orders/{order_num_a}", headers=headers_b)
    assert other_res.status_code == 404

    # 3. Unauthenticated request with order number alone cannot retrieve private order
    anon_res = await client.get(f"/api/v1/orders/{order_num_a}")
    assert anon_res.status_code == 404

    # 4. Guest checkout returns unguessable receipt_token; valid token works, invalid rejected
    guest_order = await _place_sample_order(client, email="guest@example.com")
    guest_num = guest_order["order_number"]
    guest_token = guest_order["receipt_token"]
    assert guest_token and len(guest_token) >= 32

    assert (await client.get(f"/api/v1/orders/{guest_num}")).status_code == 404
    # Query-string token must not be accepted (prevents log/referrer exposure)
    assert (
        await client.get(
            f"/api/v1/orders/{guest_num}",
            params={"receipt_token": guest_token},
        )
    ).status_code == 404
    assert (
        await client.get(
            f"/api/v1/orders/{guest_num}",
            headers={"X-Order-Receipt-Token": "forged-token-0000"},
        )
    ).status_code == 404
    valid_guest = await client.get(
        f"/api/v1/orders/{guest_num}",
        headers={"X-Order-Receipt-Token": guest_token},
    )
    assert valid_guest.status_code == 200
    assert valid_guest.json()["order_number"] == guest_num

    # 5. Cross-order guest receipt token reuse is rejected
    guest_order_2 = await _place_sample_order(client, email="guest2@example.com")
    cross_order_res = await client.get(
        f"/api/v1/orders/{guest_order_2['order_number']}",
        headers={"X-Order-Receipt-Token": guest_token},
    )
    assert cross_order_res.status_code == 404

    # 6. Nonexistent and unauthorized orders return indistinguishable 404 responses
    nonexistent_res = await client.get("/api/v1/orders/AUR-9999-MISSING")
    assert nonexistent_res.status_code == 404
    assert set(nonexistent_res.json().keys()) == set(other_res.json().keys())
