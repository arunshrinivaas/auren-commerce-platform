"""Verification tests for the 60-product catalogue expansion and COMING_SOON checkout guard."""

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from app.commerce.models import Product, ProductVariant
from app.commerce.seed_catalogue_60 import seed_catalogue_60


@pytest.mark.asyncio
async def test_60_product_catalogue_distribution_and_checkout_guard(
    client: AsyncClient,
    test_session_factory,
) -> None:
    """Seed the 50 COMING_SOON products alongside the 10 APPROVED ones and verify API & cart guards."""
    async with test_session_factory() as db_session:
        pre_total = await db_session.scalar(select(func.count(Product.id)))
        result = await seed_catalogue_60(db_session)
        assert result["created_products"] == 50

        total = await db_session.scalar(select(func.count(Product.id)))
        assert total == pre_total + 50

        coming_soon_count = await db_session.scalar(
            select(func.count(Product.id)).where(Product.approval_status == "COMING_SOON")
        )
        assert coming_soon_count == 50

    # Department counts via public API
    all_res = await client.get("/api/v1/products?page_size=100")
    assert all_res.status_code == 200
    assert all_res.json()["total"] == pre_total + 50

    clothing_res = await client.get("/api/v1/products?department=clothing&page_size=100")
    assert clothing_res.status_code == 200
    assert clothing_res.json()["total"] >= 35

    form_res = await client.get("/api/v1/products?department=form&page_size=100")
    assert form_res.status_code == 200
    assert form_res.json()["total"] >= 5

    rituals_res = await client.get("/api/v1/products?department=rituals&page_size=100")
    assert rituals_res.status_code == 200
    assert rituals_res.json()["total"] == 20

    # PDP for a COMING_SOON product exposes provenance and is_coming_soon=True
    pdp_res = await client.get("/api/v1/products/daily-facial-cleanser")
    assert pdp_res.status_code == 200
    pdp_data = pdp_res.json()
    assert pdp_data["is_coming_soon"] is True
    assert pdp_data["approval_status"] == "COMING_SOON"
    assert pdp_data["provenance_label"]

    # Cart API must reject COMING_SOON variants
    coming_soon_variant_id = pdp_data["variants"][0]["id"]
    cart_reject = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": coming_soon_variant_id, "quantity": 1},
    )
    assert cart_reject.status_code == 400

    # Existing APPROVED product variant can still be added to cart
    async with test_session_factory() as db_session:
        approved_variant = await db_session.scalar(
            select(ProductVariant)
            .join(Product, ProductVariant.product_id == Product.id)
            .where(Product.approval_status == "APPROVED", ProductVariant.stock_quantity > 0)
        )
        assert approved_variant is not None

    cart_ok = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": approved_variant.id, "quantity": 1},
    )
    assert cart_ok.status_code == 200
    assert cart_ok.json()["item_count"] == 1
