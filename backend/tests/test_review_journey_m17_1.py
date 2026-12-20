"""Genuine customer review ownership, eligibility & isolation tests (Milestone 17.1B)."""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.commerce.models import Order, Product, ProductReview


async def _auth_buyer(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "first_name": "Review",
            "last_name": "Buyer",
        },
    )
    assert reg.status_code in (200, 201), reg.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['token']['access_token']}"}


@pytest.mark.asyncio
async def test_customer_review_eligibility_duplicate_and_synthetic_isolation(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    headers_buyer = await _auth_buyer(client, f"rev-{uuid.uuid4().hex[:6]}@example.com")

    # 1. Unpurchased product review is rejected (403)
    unpurchased = await client.post(
        "/api/v1/products/boxy-poplin-overshirt/reviews",
        headers=headers_buyer,
        json={
            "rating": 5,
            "title": "Great fit",
            "body": "Crisp cotton poplin with clean tailoring.",
            "fit_feedback": "TRUE_TO_SIZE",
        },
    )
    assert unpurchased.status_code == 403

    # 2. Place order & mark DELIVERED
    prod = await client.get("/api/v1/products/boxy-poplin-overshirt")
    variant_id = next(v["id"] for v in prod.json()["variants"] if v["stock_quantity"] > 0)
    await client.post(
        "/api/v1/cart/items",
        headers=headers_buyer,
        json={"variant_id": variant_id, "quantity": 1},
    )
    chk = await client.post(
        "/api/v1/checkout",
        headers=headers_buyer,
        json={
            "email": "rev-buyer@example.com",
            "shipping_address": {
                "recipient_name": "Review Buyer",
                "line1": "10 Lavelle Road",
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
    order_num = chk.json()["order_number"]

    async with test_session_factory() as s:
        ord_row = await s.scalar(select(Order).where(Order.order_number == order_num))
        assert ord_row is not None
        ord_row.status = "DELIVERED"
        # Also seed a synthetic demo review on the same product to verify isolation
        prod_id = await s.scalar(
            select(Product.id).where(Product.slug == "boxy-poplin-overshirt")
        )
        assert prod_id is not None
        s.add(
            ProductReview(
                id=str(uuid.uuid4()),
                product_id=prod_id,
                customer_id=ord_row.customer_id,
                rating=5,
                title="Synthetic Demo Title",
                body="Synthetic demo body should stay hidden.",
                fit_feedback="TRUE_TO_SIZE",
                verified_purchase=False,
                status="PUBLISHED",
                is_demo=True,
                review_origin="SYNTHETIC_DEMO",
                reviewer_display_name="Demo User",
            )
        )
        await s.commit()

    # 3. Invalid rating rejected (422)
    bad_rating = await client.post(
        "/api/v1/products/boxy-poplin-overshirt/reviews",
        headers=headers_buyer,
        json={"rating": 6, "title": "Bad", "body": "Invalid rating value test."},
    )
    assert bad_rating.status_code == 422

    # 4. Valid review succeeds with verified CUSTOMER origin
    created = await client.post(
        "/api/v1/products/boxy-poplin-overshirt/reviews",
        headers=headers_buyer,
        json={
            "rating": 5,
            "title": "Architectural poplin",
            "body": "Crisp fabric and clean concealed placket.",
            "fit_feedback": "TRUE_TO_SIZE",
        },
    )
    assert created.status_code == 201, created.text
    rev_body = created.json()
    assert rev_body["verified_purchase"] is True
    assert rev_body["is_demo"] is False

    # 5. Duplicate review rejected (409)
    dup = await client.post(
        "/api/v1/products/boxy-poplin-overshirt/reviews",
        headers=headers_buyer,
        json={
            "rating": 4,
            "title": "Second attempt",
            "body": "Should be rejected as duplicate.",
        },
    )
    assert dup.status_code == 409

    # 6. Public review listing returns genuine CUSTOMER review only, never SYNTHETIC_DEMO
    pub = await client.get("/api/v1/products/boxy-poplin-overshirt/reviews")
    assert pub.status_code == 200
    titles = [r["title"] for r in pub.json()["reviews"]]
    assert "Architectural poplin" in titles
    assert "Synthetic Demo Title" not in titles
