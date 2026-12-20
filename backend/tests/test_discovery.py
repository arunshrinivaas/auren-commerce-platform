"""Comprehensive tests for Recently Viewed Products and Category-Aware Comparison."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.commerce.models import Product
from app.commerce.seed_catalogue_60 import seed_catalogue_60
from app.commerce.seed_catalogue_100 import seed_catalogue_100
from app.commerce.services.discovery_service import (
    reset_discovery_rate_limits_for_testing,
)


async def _register_and_login(
    client: AsyncClient,
    email: str,
    *,
    guest_discovery_token: str | None = None,
) -> str:
    headers = (
        {"X-Discovery-Session": guest_discovery_token}
        if guest_discovery_token
        else {}
    )
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "first_name": "Disc",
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
    reset_discovery_rate_limits_for_testing()
    yield
    reset_discovery_rate_limits_for_testing()


@pytest.mark.asyncio
async def test_recently_viewed_dedup_limit_and_clear(
    client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        await seed_catalogue_60(session)
        await seed_catalogue_100(session)
        products = (
            await session.execute(
                select(Product).where(
                    Product.is_active.is_(True),
                    Product.approval_status.in_(("APPROVED", "COMING_SOON")),
                )
            )
        ).scalars().all()
    assert len(products) >= 22

    token = await _register_and_login(client, "rv_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Record 22 distinct products -> capped at 20
    for prod in products[:22]:
        res = await client.post(
            "/api/v1/discovery/recently-viewed",
            json={"product_id": prod.id},
            headers=headers,
        )
        assert res.status_code == 200

    state = (
        await client.get("/api/v1/discovery/recently-viewed", headers=headers)
    ).json()
    assert state["count"] == 20

    # Revisit products[2] -> deduplicates and moves to top (index 0)
    revisit = await client.post(
        "/api/v1/discovery/recently-viewed",
        json={"product_id": products[2].id},
        headers=headers,
    )
    assert revisit.status_code == 200
    assert revisit.json()["count"] == 20
    assert revisit.json()["items"][0]["product_id"] == products[2].id

    # Invalid product rejected with 404
    bad = await client.post(
        "/api/v1/discovery/recently-viewed",
        json={"product_id": "invalid-prod-id"},
        headers=headers,
    )
    assert bad.status_code == 404

    # Remove single item & clear all
    rem = await client.delete(
        f"/api/v1/discovery/recently-viewed/{products[2].id}",
        headers=headers,
    )
    assert rem.status_code == 200
    assert rem.json()["count"] == 19

    clr = await client.delete(
        "/api/v1/discovery/recently-viewed",
        headers=headers,
    )
    assert clr.status_code == 200
    assert clr.json()["count"] == 0


@pytest.mark.asyncio
async def test_guest_discovery_persistence_and_merge_on_login(
    client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        await seed_catalogue_60(session)
        p1 = (
            await session.execute(
                select(Product).where(Product.slug == "boxy-poplin-overshirt")
            )
        ).scalar_one()
        p2 = (
            await session.execute(
                select(Product).where(Product.slug == "classic-woven-boxer")
            )
        ).scalar_one()

    # Guest views p1 and adds p1 + p2 to comparison
    rv_res = await client.post(
        "/api/v1/discovery/recently-viewed",
        json={"product_id": p1.id},
    )
    assert rv_res.status_code == 200
    guest_token = rv_res.headers.get("X-Discovery-Session")
    assert guest_token and len(guest_token) >= 24

    cmp1 = await client.post(
        "/api/v1/discovery/comparison/items",
        json={"product_id": p1.id},
        headers={"X-Discovery-Session": guest_token},
    )
    assert cmp1.status_code == 200
    cmp2 = await client.post(
        "/api/v1/discovery/comparison/items",
        json={"product_id": p2.id},
        headers={"X-Discovery-Session": guest_token},
    )
    assert cmp2.status_code == 200
    assert cmp2.json()["count"] == 2

    # Register & login with guest token -> merges both history and comparison
    jwt_token = await _register_and_login(
        client,
        "merged_disc@example.com",
        guest_discovery_token=guest_token,
    )
    auth_hdr = {"Authorization": f"Bearer {jwt_token}"}

    merged_rv = (
        await client.get("/api/v1/discovery/recently-viewed", headers=auth_hdr)
    ).json()
    assert merged_rv["is_authenticated"] is True
    assert merged_rv["count"] == 1
    assert merged_rv["items"][0]["slug"] == "boxy-poplin-overshirt"

    merged_cmp = (
        await client.get("/api/v1/discovery/comparison", headers=auth_hdr)
    ).json()
    assert merged_cmp["is_authenticated"] is True
    assert merged_cmp["count"] == 2


@pytest.mark.asyncio
async def test_comparison_limit_duplicates_isolation_and_category_specs(
    client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        await seed_catalogue_60(session)
        await seed_catalogue_100(session)
        clothing_prods = (
            await session.execute(
                select(Product)
                .where(
                    Product.is_active.is_(True),
                    Product.approval_status.in_(("APPROVED", "COMING_SOON")),
                )
                .limit(5)
            )
        ).scalars().all()
        ritual_prod = (
            await session.execute(
                select(Product).where(Product.slug == "daily-facial-cleanser")
            )
        ).scalar_one()

    token_a = await _register_and_login(client, "cmp_a@example.com")
    token_b = await _register_and_login(client, "cmp_b@example.com")
    hdr_a = {"Authorization": f"Bearer {token_a}"}
    hdr_b = {"Authorization": f"Bearer {token_b}"}

    # Add 4 items + duplicate idempotent check
    for p in clothing_prods[:4]:
        res = await client.post(
            "/api/v1/discovery/comparison/items",
            json={"product_id": p.id},
            headers=hdr_a,
        )
        assert res.status_code == 200

    dup = await client.post(
        "/api/v1/discovery/comparison/items",
        json={"product_id": clothing_prods[0].id},
        headers=hdr_a,
    )
    assert dup.status_code == 200
    assert dup.json()["count"] == 4

    # 5th item rejected with 400
    fifth = await client.post(
        "/api/v1/discovery/comparison/items",
        json={"product_id": clothing_prods[4].id},
        headers=hdr_a,
    )
    assert fifth.status_code == 400

    # Isolation: Customer B has 0 comparison items
    b_state = (
        await client.get("/api/v1/discovery/comparison", headers=hdr_b)
    ).json()
    assert b_state["count"] == 0

    # Category-aware Rituals check: unverified Ingredients -> "Not specified"
    r_add = await client.post(
        "/api/v1/discovery/comparison/items",
        json={"product_id": ritual_prod.id},
        headers=hdr_b,
    )
    assert r_add.status_code == 200
    rdata = r_add.json()
    assert rdata["department_mode"] == "rituals"
    rows_by_key = {r["key"]: r for r in rdata["rows"]}
    assert rows_by_key["ingredients"]["values"][ritual_prod.id] == "Not specified"
