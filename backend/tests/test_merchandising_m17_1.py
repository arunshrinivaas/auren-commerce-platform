"""Merchandising Ready-to-Ship availability tests (Milestone 17.1A)."""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.commerce.models import Category, Product, ProductVariant


@pytest.mark.asyncio
async def test_ready_to_ship_filter_returns_only_approved_in_stock_products(
    client: AsyncClient,
    test_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    # Seed one COMING_SOON zero-stock product to verify exclusion
    async with test_session_factory() as s:
        cat_id = await s.scalar(select(Category.id).limit(1))
        assert cat_id is not None
        p = Product(
            id=str(uuid.uuid4()),
            slug=f"coming-soon-{uuid.uuid4().hex[:6]}",
            sku_prefix=f"CS-{uuid.uuid4().hex[:4].upper()}",
            name="Coming Soon Test Coat",
            subtitle="By Enquiry · Outerwear",
            description="Test coming soon item.",
            fabric_and_care="100% Wool",
            fit_notes="Relaxed fit",
            price_paise=1250000,
            currency="INR",
            category_id=cat_id,
            is_active=True,
            approval_status="COMING_SOON",
        )
        s.add(p)
        s.add(
            ProductVariant(
                id=str(uuid.uuid4()),
                product_id=p.id,
                sku=f"{p.sku_prefix}-BLK-M",
                color_name="Black",
                color_hex="#111111",
                size="M",
                stock_quantity=0,
                is_active=True,
            )
        )
        await s.commit()

    all_res = await client.get("/api/v1/products", params={"page_size": 100})
    assert all_res.status_code == 200
    all_total = all_res.json()["total"]

    rts_res = await client.get(
        "/api/v1/products", params={"ready_to_ship": "true", "page_size": 100}
    )
    assert rts_res.status_code == 200
    body = rts_res.json()
    assert body["total"] == all_total - 1
    for item in body["items"]:
        assert item["in_stock"] is True
        assert item["is_purchasable"] is True
        assert item["approval_status"] == "APPROVED"

    # Combining ready_to_ship with category=shirts returns only approved shirts
    shirts_res = await client.get(
        "/api/v1/products",
        params={"ready_to_ship": "true", "category": "shirts", "page_size": 24},
    )
    assert shirts_res.status_code == 200
    assert shirts_res.json()["total"] >= 2
    for item in shirts_res.json()["items"]:
        assert item["approval_status"] == "APPROVED"
        assert item["in_stock"] is True

    # Combining ready_to_ship with unstocked department returns 0
    empty_res = await client.get(
        "/api/v1/products",
        params={"ready_to_ship": "true", "department": "footwear", "page_size": 24},
    )
    assert empty_res.status_code == 200
    assert empty_res.json()["total"] == 0
