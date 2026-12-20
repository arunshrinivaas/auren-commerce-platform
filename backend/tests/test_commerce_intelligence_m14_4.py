"""Milestone 14.4 tests: Commerce Intelligence, Cart Insights, Replenishment & Quality Metrics."""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.commerce.database import AsyncSessionLocal
from app.commerce.models import Customer, Order, OrderItem, Product, ProductVariant
from app.commerce.services.commerce_intelligence_service import (
    complete_look_intelligence,
    discover_commerce_products,
)
from app.core.security import create_access_token
from app.main import app


async def _create_customer(email: str) -> tuple[Customer, str]:
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        c = Customer(
            id=str(uuid.uuid4()),
            email=email,
            first_name="Comm",
            last_name="Tester",
            password_hash="not-for-login",
            role="CUSTOMER",
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        session.add(c)
        await session.commit()
        await session.refresh(c)
        return c, create_access_token(c.id, {"role": c.role})[0]


@pytest.mark.asyncio
async def test_discover_complete_look_and_budget():
    customer, token = await _create_customer(f"ci-disc-{uuid.uuid4()}@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncSessionLocal() as session:
        shirt = (
            await session.execute(
                select(Product).where(Product.slug == "boxy-poplin-overshirt")
            )
        ).scalar_one()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        r_sim = await client.get(
            f"/api/v1/commerce-intelligence/discover?mode=similar&anchor_product_id={shirt.id}",
            headers=headers,
        )
        assert r_sim.status_code == 200

        r_cross = await client.get(
            f"/api/v1/commerce-intelligence/discover?mode=cross_category&anchor_product_id={shirt.id}&max_price_inr=12000",
            headers=headers,
        )
        assert r_cross.status_code == 200
        for item in r_cross.json()["items"]:
            assert item["product_id"] != shirt.id
            assert item["price_paise"] <= 1200000

        r_look = await client.get(
            f"/api/v1/commerce-intelligence/complete-look?anchor_product_id={shirt.id}&max_price_inr=12000",
            headers=headers,
        )
        assert r_look.status_code == 200
        look_items = r_look.json()["items"]
        assert len(look_items) >= 1
        seen = set()
        for item in look_items:
            assert item["product_id"] not in seen
            seen.add(item["product_id"])
            assert item["price_paise"] <= 1200000
            assert "complements" in item["reason"].lower() or "balances" in item["reason"].lower()


@pytest.mark.asyncio
async def test_cart_intelligence_read_only_and_post_purchase_replenishment():
    customer, token = await _create_customer(f"ci-cart-{uuid.uuid4()}@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncSessionLocal() as session:
        shirt = (
            await session.execute(
                select(Product).where(Product.slug == "boxy-poplin-overshirt")
            )
        ).scalar_one()
        variant = (
            await session.execute(
                select(ProductVariant)
                .where(
                    ProductVariant.product_id == shirt.id,
                    ProductVariant.is_active.is_(True),
                    ProductVariant.stock_quantity > 0,
                )
                .limit(1)
            )
        ).scalar_one()

        # Also create a durable-only order to confirm replenishment does NOT suggest replacing durable garments
        now = datetime.now(timezone.utc)
        o = Order(
            id=str(uuid.uuid4()),
            order_number=f"AUR-CI-{uuid.uuid4().hex[:8].upper()}",
            customer_id=customer.id,
            email=customer.email,
            status="DELIVERED",
            payment_status="SIMULATED",
            currency="INR",
            subtotal_paise=shirt.price_paise,
            shipping_paise=0,
            tax_paise=0,
            total_paise=shirt.price_paise,
            shipping_method="Standard",
            shipping_address_json="{}",
            created_at=now,
            updated_at=now,
        )
        oi = OrderItem(
            id=str(uuid.uuid4()),
            order_id=o.id,
            product_id=shirt.id,
            fulfillment_mode="READY_TO_WEAR",
            product_name=shirt.name,
            variant_label="M",
            sku=variant.sku,
            quantity=1,
            unit_price_paise=shirt.price_paise,
            line_total_paise=shirt.price_paise,
            created_at=now,
        )
        session.add(o)
        session.add(oi)
        await session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        add_r = await client.post(
            "/api/v1/cart/items",
            headers=headers,
            json={"variant_id": variant.id, "quantity": 1},
        )
        assert add_r.status_code == 200
        cart_sess = add_r.headers["X-Cart-Session"]

        ci_r = await client.get(
            "/api/v1/commerce-intelligence/cart-insights",
            headers={**headers, "X-Cart-Session": cart_sess},
        )
        assert ci_r.status_code == 200
        ci_data = ci_r.json()
        assert ci_data["item_count"] == 1
        assert any(n["kind"] == "INCOMPLETE_OUTFIT" for n in ci_data["notices"])

        # Verify cart was NOT mutated
        cart_check = await client.get(
            "/api/v1/cart",
            headers={**headers, "X-Cart-Session": cart_sess},
        )
        assert cart_check.json()["item_count"] == 1

        # Post-purchase insights: durable shirt must NOT appear in replenishment_candidates
        ppi_r = await client.get(
            "/api/v1/commerce-intelligence/post-purchase-insights",
            headers=headers,
        )
        assert ppi_r.status_code == 200
        assert ppi_r.json()["replenishment_candidates"] == []

        # Assistant routing for replenishment & alternatives
        ast_rep = await client.post(
            "/api/v1/intelligence/assistant/chat",
            headers=headers,
            json={
                "message": "Do I need to replenish any of my grooming products?",
                "context": {"page_context": "orders"},
                "history": [],
            },
        )
        assert ast_rep.status_code == 200
        assert "commerce_intelligence" in ast_rep.json()["specialists_used"]
        assert "no consumable" in ast_rep.json()["answer"].lower()


@pytest.mark.asyncio
async def test_recommendation_quality_metrics():
    customer, _ = await _create_customer(f"ci-eval-{uuid.uuid4()}@example.com")
    async with AsyncSessionLocal() as session:
        shirt = (
            await session.execute(
                select(Product).where(Product.slug == "boxy-poplin-overshirt")
            )
        ).scalar_one()

        t0 = time.monotonic()
        look = await complete_look_intelligence(
            session, customer, anchor_product_id=shirt.id, max_price_inr=12000, limit=3
        )
        disc = await discover_commerce_products(
            session, customer, mode="cross_category", anchor_product_id=shirt.id, max_price_inr=12000, limit=4
        )
        latency_ms = (time.monotonic() - t0) * 1000.0

        all_items = look.items + disc.items
        assert len(all_items) >= 3
        budget_violations = sum(1 for i in all_items if i.price_paise > 1200000)
        look_ids = [i.product_id for i in look.items]
        dup_rate = 1.0 - (len(set(look_ids)) / len(look_ids))
        cat_diversity = len({i.category_slug for i in look.items}) / len(look.items)

        assert budget_violations == 0
        assert dup_rate == 0.0
        assert cat_diversity >= 0.66
        assert latency_ms < 2000.0
