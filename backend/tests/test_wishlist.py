"""Comprehensive tests for Wishlist and Saved Collections."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.commerce.models import Product, SavedCollection
from app.commerce.seed_catalogue_60 import seed_catalogue_60
from app.commerce.services.wishlist_service import (
    create_collection,
    reset_rate_limits_for_testing,
)


async def _register_and_login(
    client: AsyncClient,
    email: str,
    *,
    guest_wishlist_token: str | None = None,
) -> str:
    headers = (
        {"X-Wishlist-Session": guest_wishlist_token}
        if guest_wishlist_token
        else {}
    )
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "first_name": "Wish",
            "last_name": "Tester",
        },
        headers=headers,
    )
    assert reg.status_code in (200, 201), reg.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
        headers=headers,
    )
    assert login.status_code == 200, login.text
    return login.json()["token"]["access_token"]


@pytest.fixture(autouse=True)
def _clear_rate_limits():
    reset_rate_limits_for_testing()
    yield
    reset_rate_limits_for_testing()


@pytest.mark.asyncio
async def test_wishlist_add_remove_duplicate_and_coming_soon(
    client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        await seed_catalogue_60(session)
        live_prod = (
            await session.execute(
                select(Product).where(Product.slug == "boxy-poplin-overshirt")
            )
        ).scalar_one()
        coming_prod = (
            await session.execute(
                select(Product).where(Product.slug == "classic-woven-boxer")
            )
        ).scalar_one()

    token = await _register_and_login(client, "wish_user1@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Add live product
    add1 = await client.post(
        "/api/v1/wishlist/items",
        json={"product_id": live_prod.id},
        headers=headers,
    )
    assert add1.status_code == 200
    assert add1.json()["default_count"] == 1
    assert add1.json()["distinct_product_count"] == 1

    # Duplicate add is idempotent
    add_dup = await client.post(
        "/api/v1/wishlist/items",
        json={"product_id": live_prod.id},
        headers=headers,
    )
    assert add_dup.status_code == 200
    assert add_dup.json()["default_count"] == 1

    # Add Coming Soon product and verify status preserved
    add_cs = await client.post(
        "/api/v1/wishlist/items",
        json={"product_id": coming_prod.id},
        headers=headers,
    )
    assert add_cs.status_code == 200
    assert add_cs.json()["default_count"] == 2
    items_by_slug = {
        i["slug"]: i for i in add_cs.json()["collections"][0]["items"]
    }
    assert items_by_slug["classic-woven-boxer"]["is_coming_soon"] is True
    assert items_by_slug["boxy-poplin-overshirt"]["is_coming_soon"] is False

    # Count endpoint
    cnt = await client.get("/api/v1/wishlist/count", headers=headers)
    assert cnt.status_code == 200
    assert cnt.json()["default_count"] == 2
    assert cnt.json()["distinct_product_count"] == 2

    # Remove one item
    rem = await client.delete(
        f"/api/v1/wishlist/items/{live_prod.id}",
        headers=headers,
    )
    assert rem.status_code == 200
    assert rem.json()["default_count"] == 1

    # Invalid product returns 404
    bad = await client.post(
        "/api/v1/wishlist/items",
        json={"product_id": "nonexistent-product-id"},
        headers=headers,
    )
    assert bad.status_code == 404


@pytest.mark.asyncio
async def test_guest_persistence_and_merge_on_login(
    client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        await seed_catalogue_60(session)
        live_prod = (
            await session.execute(
                select(Product).where(Product.slug == "boxy-poplin-overshirt")
            )
        ).scalar_one()
        coming_prod = (
            await session.execute(
                select(Product).where(Product.slug == "classic-woven-boxer")
            )
        ).scalar_one()

    # Guest adds item -> receives opaque X-Wishlist-Session header
    g_add = await client.post(
        "/api/v1/wishlist/items",
        json={"product_id": live_prod.id},
    )
    assert g_add.status_code == 200
    guest_token = g_add.headers.get("X-Wishlist-Session")
    assert guest_token and len(guest_token) >= 24

    # Guest creates named collection and adds item
    g_col = await client.post(
        "/api/v1/wishlist/collections",
        json={"name": "Tailoring Edit"},
        headers={"X-Wishlist-Session": guest_token},
    )
    assert g_col.status_code == 201
    g_col_id = g_col.json()["id"]

    g_col_item = await client.post(
        f"/api/v1/wishlist/collections/{g_col_id}/items",
        json={"product_id": coming_prod.id},
        headers={"X-Wishlist-Session": guest_token},
    )
    assert g_col_item.status_code == 200
    assert g_col_item.json()["distinct_product_count"] == 2
    assert g_col_item.json()["collection_count"] == 2

    # Register & login with guest token -> auto-merges into customer account
    jwt_token = await _register_and_login(
        client,
        "merged_user@example.com",
        guest_wishlist_token=guest_token,
    )
    state_res = await client.get(
        "/api/v1/wishlist",
        headers={"Authorization": f"Bearer {jwt_token}"},
    )
    assert state_res.status_code == 200
    state = state_res.json()
    assert state["is_authenticated"] is True
    assert state["distinct_product_count"] == 2
    assert state["collection_count"] == 2
    col_names = {c["name"] for c in state["collections"]}
    assert {"Wishlist", "Tailoring Edit"}.issubset(col_names)


@pytest.mark.asyncio
async def test_collection_ownership_isolation_and_default_protection(
    client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        await seed_catalogue_60(session)
        live_prod = (
            await session.execute(
                select(Product).where(Product.slug == "boxy-poplin-overshirt")
            )
        ).scalar_one()

    token_a = await _register_and_login(client, "owner_a@example.com")
    token_b = await _register_and_login(client, "owner_b@example.com")
    hdr_a = {"Authorization": f"Bearer {token_a}"}
    hdr_b = {"Authorization": f"Bearer {token_b}"}

    # Owner A creates collection
    col_res = await client.post(
        "/api/v1/wishlist/collections",
        json={"name": "Summer Capsule"},
        headers=hdr_a,
    )
    assert col_res.status_code == 201
    col_id = col_res.json()["id"]

    # Owner B cannot rename, add to, or delete Owner A's collection
    assert (
        await client.patch(
            f"/api/v1/wishlist/collections/{col_id}",
            json={"name": "Hijacked"},
            headers=hdr_b,
        )
    ).status_code == 404
    assert (
        await client.post(
            f"/api/v1/wishlist/collections/{col_id}/items",
            json={"product_id": live_prod.id},
            headers=hdr_b,
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"/api/v1/wishlist/collections/{col_id}",
            headers=hdr_b,
        )
    ).status_code == 404

    # Owner A can rename and delete non-default collection
    ren = await client.patch(
        f"/api/v1/wishlist/collections/{col_id}",
        json={"name": "Monsoon Capsule"},
        headers=hdr_a,
    )
    assert ren.status_code == 200
    assert ren.json()["name"] == "Monsoon Capsule"

    # Default collection cannot be deleted
    state_a = (await client.get("/api/v1/wishlist", headers=hdr_a)).json()
    default_col = next(c for c in state_a["collections"] if c["is_default"])
    del_def = await client.delete(
        f"/api/v1/wishlist/collections/{default_col['id']}",
        headers=hdr_a,
    )
    assert del_def.status_code == 400

    del_ok = await client.delete(
        f"/api/v1/wishlist/collections/{col_id}",
        headers=hdr_a,
    )
    assert del_ok.status_code == 200
    assert del_ok.json()["collection_count"] == 1


@pytest.mark.asyncio
async def test_guest_rate_limit_and_transaction_rollback(
    client: AsyncClient,
    test_session_factory,
) -> None:
    # Guest rate limit enforced at 60 requests / 60s
    for _ in range(60):
        res = await client.post(
            "/api/v1/wishlist/items",
            json={"product_id": "nonexistent"},
            headers={"X-Wishlist-Session": "abcdefghijklmnopqrstuvwxyz123456"},
        )
        assert res.status_code == 404

    limited = await client.post(
        "/api/v1/wishlist/items",
        json={"product_id": "nonexistent"},
        headers={"X-Wishlist-Session": "abcdefghijklmnopqrstuvwxyz123456"},
    )
    assert limited.status_code == 429

    # Transaction rollback check: duplicate collection name rolls back cleanly
    async with test_session_factory() as session:
        guest = "guest_tx_rollback_token_1234567890"
        await create_collection(
            session, customer_id=None, guest_token=guest, name="Evening"
        )
        with pytest.raises(Exception):
            await create_collection(
                session, customer_id=None, guest_token=guest, name="evening"
            )
        cols = (
            await session.execute(
                select(SavedCollection).where(SavedCollection.guest_token == guest)
            )
        ).scalars().all()
        assert len(cols) == 2  # Default Wishlist + Evening only
