"""Automated API test suite for AUREN commerce."""

import sqlite3
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.commerce.models import ProductVariant


def _sample_address() -> dict:
    return {
        "recipient_name": "Arjun Mehta",
        "line1": "14 Linking Road",
        "line2": "Bandra West",
        "city": "Mumbai",
        "state": "Maharashtra",
        "postal_code": "400050",
        "country": "IN",
        "phone": "+919820012345",
    }


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient) -> None:
    res = await client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["service"] == "auren-commerce"
    assert data["currency"] == "INR"


@pytest.mark.asyncio
async def test_categories_and_collections(client: AsyncClient) -> None:
    cat_res = await client.get("/api/v1/categories")
    assert cat_res.status_code == 200
    cats = cat_res.json()
    assert len(cats) == 7
    assert {c["slug"] for c in cats} >= {"shirts", "trousers", "outerwear", "accessories"}

    col_res = await client.get("/api/v1/collections")
    assert col_res.status_code == 200
    cols = col_res.json()
    assert len(cols) == 3

    detail_res = await client.get("/api/v1/collections/architectural-essentials")
    assert detail_res.status_code == 200
    assert detail_res.json()["collection"]["slug"] == "architectural-essentials"
    assert len(detail_res.json()["products"]) >= 1

    missing_res = await client.get("/api/v1/collections/does-not-exist")
    assert missing_res.status_code == 404


@pytest.mark.asyncio
async def test_product_filtering_sorting_and_pagination(client: AsyncClient) -> None:
    res = await client.get("/api/v1/products?category=shirts&page=1&page_size=1")
    assert res.status_code == 200
    body = res.json()
    assert body["page"] == 1
    assert body["page_size"] == 1
    assert body["total"] >= 2
    assert len(body["items"]) == 1
    assert body["items"][0]["category_slug"] == "shirts"

    new_res = await client.get("/api/v1/products?new_arrival=true&sort=price_asc")
    assert new_res.status_code == 200
    prices = [item["price_paise"] for item in new_res.json()["items"]]
    assert prices == sorted(prices)

    search_res = await client.get("/api/v1/products?q=Merino&size=M&color=Charcoal")
    assert search_res.status_code == 200
    assert any(p["slug"] == "fine-merino-crewneck" for p in search_res.json()["items"])


@pytest.mark.asyncio
async def test_product_detail(client: AsyncClient) -> None:
    res = await client.get("/api/v1/products/boxy-poplin-overshirt")
    assert res.status_code == 200
    data = res.json()
    assert data["slug"] == "boxy-poplin-overshirt"
    assert data["currency"] == "INR"
    assert data["price_paise"] == 680000
    assert len(data["variants"]) == 8
    assert len(data["images"]) >= 1

    missing = await client.get("/api/v1/products/non-existent-item")
    assert missing.status_code == 404


@pytest.mark.asyncio
async def test_guest_cart_crud_and_session_isolation(client: AsyncClient) -> None:
    prod_res = await client.get("/api/v1/products/heavyweight-jersey-tee")
    variant_id = prod_res.json()["variants"][0]["id"]

    # Create guest cart
    cart_res = await client.get("/api/v1/cart")
    assert cart_res.status_code == 200
    session_a = cart_res.headers["X-Cart-Session"]
    assert cart_res.json()["items"] == []

    # Add item
    add_res = await client.post(
        "/api/v1/cart/items",
        headers={"X-Cart-Session": session_a},
        json={"variant_id": variant_id, "quantity": 2},
    )
    assert add_res.status_code == 200
    cart_data = add_res.json()
    assert cart_data["item_count"] == 2
    assert cart_data["subtotal_paise"] == 640000
    item_id = cart_data["items"][0]["id"]

    # Unrelated session cannot update or delete Session A's item
    other_cart = (await client.get("/api/v1/cart")).headers["X-Cart-Session"]
    forbidden_patch = await client.patch(
        f"/api/v1/cart/items/{item_id}",
        headers={"X-Cart-Session": other_cart},
        json={"quantity": 1},
    )
    assert forbidden_patch.status_code == 404

    # Update item quantity
    upd_res = await client.patch(
        f"/api/v1/cart/items/{item_id}",
        headers={"X-Cart-Session": session_a},
        json={"quantity": 1},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["item_count"] == 1

    # Remove item
    del_res = await client.delete(
        f"/api/v1/cart/items/{item_id}",
        headers={"X-Cart-Session": session_a},
    )
    assert del_res.status_code == 200
    assert del_res.json()["items"] == []


@pytest.mark.asyncio
async def test_cart_insufficient_stock(client: AsyncClient) -> None:
    prod_res = await client.get("/api/v1/products/linen-pocket-square")
    variant_id = prod_res.json()["variants"][0]["id"]  # stock = 5

    res = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_id, "quantity": 10},
    )
    assert res.status_code == 400
    assert "Insufficient stock" in res.json()["detail"]


@pytest.mark.asyncio
async def test_customer_auth_and_account_flow(client: AsyncClient) -> None:
    # Add item as guest first
    prod_res = await client.get("/api/v1/products/linen-pocket-square")
    variant_id = prod_res.json()["variants"][0]["id"]
    guest_cart = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_id, "quantity": 1},
    )
    guest_session = guest_cart.headers["X-Cart-Session"]

    # Register
    reg_res = await client.post(
        "/api/v1/auth/register",
        headers={"X-Cart-Session": guest_session},
        json={
            "email": "arjun@auren.example",
            "password": "StrongPassword123!",
            "first_name": "Arjun",
            "last_name": "Mehta",
        },
    )
    assert reg_res.status_code == 201
    reg_body = reg_res.json()
    assert "password_hash" not in reg_body["customer"]
    token = reg_body["token"]["access_token"]

    # Invalid credentials
    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "arjun@auren.example", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Unauthenticated account access
    unauth = await client.get("/api/v1/account/me")
    assert unauth.status_code == 401

    # Login
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "arjun@auren.example", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["token"]["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    # Account access & update
    me_res = await client.get("/api/v1/account/me", headers=auth_headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "arjun@auren.example"

    upd_res = await client.put(
        "/api/v1/account/me",
        headers=auth_headers,
        json={"first_name": "Arjun K.", "default_address": _sample_address()},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["first_name"] == "Arjun K."
    assert len(upd_res.json()["addresses"]) == 1

    # Merged guest cart item is available under authenticated cart
    auth_cart = await client.get("/api/v1/cart", headers=auth_headers)
    assert auth_cart.status_code == 200
    assert auth_cart.json()["item_count"] == 1


@pytest.mark.asyncio
async def test_checkout_shipping_threshold_and_order_retrieval(
    client: AsyncClient, test_session_factory
) -> None:
    # 1. Sub-threshold order (INR 1,500 <= INR 2,999 -> INR 99 shipping)
    ps_res = await client.get("/api/v1/products/linen-pocket-square")
    ps_variant_id = ps_res.json()["variants"][0]["id"]

    add_res = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": ps_variant_id, "quantity": 1},
    )
    session_1 = add_res.headers["X-Cart-Session"]

    chk_res = await client.post(
        "/api/v1/checkout",
        headers={"X-Cart-Session": session_1},
        json={
            "email": "guest1@auren.example",
            "shipping_address": _sample_address(),
            "shipping_method": "Standard",
        },
    )
    assert chk_res.status_code == 201
    order1 = chk_res.json()
    assert order1["currency"] == "INR"
    assert order1["subtotal_paise"] == 150000
    assert order1["shipping_paise"] == 9900
    assert order1["total_paise"] == 159900
    assert order1["is_simulated_payment"] is True
    assert order1["payment_status"] == "SIMULATED_PAID"

    # Cart cleared after checkout
    after_cart = await client.get("/api/v1/cart", headers={"X-Cart-Session": session_1})
    assert after_cart.json()["items"] == []

    # Stock decremented from 5 to 4
    async with test_session_factory() as s:
        v = await s.scalar(select(ProductVariant).where(ProductVariant.id == ps_variant_id))
        assert v is not None and v.stock_quantity == 4

    # Retrieve order by order_number requires valid X-Order-Receipt-Token header for guest orders
    unauth_ord = await client.get(f"/api/v1/orders/{order1['order_number']}")
    assert unauth_ord.status_code == 404
    get_ord = await client.get(
        f"/api/v1/orders/{order1['order_number']}",
        headers={"X-Order-Receipt-Token": order1["receipt_token"]},
    )
    assert get_ord.status_code == 200
    assert get_ord.json()["order_number"] == order1["order_number"]

    # 2. Free shipping above INR 2,999 (INR 3,200 > INR 2,999 -> INR 0 shipping)
    tee_res = await client.get("/api/v1/products/heavyweight-jersey-tee")
    tee_variant_id = tee_res.json()["variants"][0]["id"]
    tee_cart = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": tee_variant_id, "quantity": 1},
    )
    session_2 = tee_cart.headers["X-Cart-Session"]
    chk2 = await client.post(
        "/api/v1/checkout",
        headers={"X-Cart-Session": session_2},
        json={
            "email": "guest2@auren.example",
            "shipping_address": _sample_address(),
        },
    )
    assert chk2.status_code == 201
    order2 = chk2.json()
    assert order2["subtotal_paise"] == 320000
    assert order2["shipping_paise"] == 0
    assert order2["total_paise"] == 320000


@pytest.mark.asyncio
async def test_checkout_insufficient_inventory_rolls_back(
    client: AsyncClient, test_session_factory
) -> None:
    ps_res = await client.get("/api/v1/products/linen-pocket-square")
    ps_variant_id = ps_res.json()["variants"][0]["id"]

    # Two separate guests both add 4 units (initial stock = 5)
    c1 = (
        await client.post(
            "/api/v1/cart/items",
            json={"variant_id": ps_variant_id, "quantity": 4},
        )
    ).headers["X-Cart-Session"]
    c2 = (
        await client.post(
            "/api/v1/cart/items",
            json={"variant_id": ps_variant_id, "quantity": 4},
        )
    ).headers["X-Cart-Session"]

    # First checkout succeeds (stock becomes 1)
    r1 = await client.post(
        "/api/v1/checkout",
        headers={"X-Cart-Session": c1},
        json={"email": "first@auren.example", "shipping_address": _sample_address()},
    )
    assert r1.status_code == 201

    # Second checkout fails with 409 Conflict and leaves stock at 1
    r2 = await client.post(
        "/api/v1/checkout",
        headers={"X-Cart-Session": c2},
        json={"email": "second@auren.example", "shipping_address": _sample_address()},
    )
    assert r2.status_code == 409

    async with test_session_factory() as s:
        v = await s.scalar(select(ProductVariant).where(ProductVariant.id == ps_variant_id))
        assert v is not None and v.stock_quantity == 1


@pytest.mark.asyncio
async def test_contact_inquiry_and_recovery_db_isolation(client: AsyncClient) -> None:
    res = await client.post(
        "/api/v1/contact",
        json={
            "name": "Rohan Kapoor",
            "email": "rohan@auren.example",
            "subject": "Sizing inquiry",
            "message": "Could you confirm the shoulder width for size M on the Boxy Poplin Overshirt?",
        },
    )
    assert res.status_code == 201
    assert res.json()["status"] == "NEW"

    # Verify recovery.db remains completely isolated
    recovery_db = Path(__file__).resolve().parents[1] / "recovery.db"
    if recovery_db.exists():
        conn = sqlite3.connect(str(recovery_db))
        tables = sorted(
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        )
        conn.close()
        assert tables == ["orders", "outbox_events", "payments"]
