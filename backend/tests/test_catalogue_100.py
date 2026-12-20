"""Verification tests for the 100-product catalogue expansion (Footwear & Accessories)."""

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from app.commerce.models import Product
from app.commerce.seed_catalogue_60 import seed_catalogue_60
from app.commerce.seed_catalogue_100 import seed_catalogue_100


@pytest.mark.asyncio
async def test_100_product_catalogue_distribution_and_checkout_guard(
    client: AsyncClient,
    test_session_factory,
) -> None:
    """Seed both expansions and verify 100-product distribution and COMING_SOON cart guard."""
    async with test_session_factory() as db_session:
        pre_total = await db_session.scalar(select(func.count(Product.id)))
        await seed_catalogue_60(db_session)
        r100 = await seed_catalogue_100(db_session)
        assert r100["created_products"] == 40

        total = await db_session.scalar(select(func.count(Product.id)))
        assert total == pre_total + 90

    fw_res = await client.get("/api/v1/products?department=footwear&page_size=100")
    assert fw_res.status_code == 200
    assert fw_res.json()["total"] == 10

    acc_res = await client.get("/api/v1/products?department=accessories&page_size=100")
    assert acc_res.status_code == 200
    assert acc_res.json()["total"] == 30

    # Footwear & Accessories PDPs expose COMING_SOON and reject cart add
    for slug in ("penny-loafer", "fine-curb-chain"):
        pdp = await client.get(f"/api/v1/products/{slug}")
        assert pdp.status_code == 200
        data = pdp.json()
        assert data["is_coming_soon"] is True
        assert data["variants"][0]["stock_quantity"] == 0
        cart_res = await client.post(
            "/api/v1/cart/items",
            json={"variant_id": data["variants"][0]["id"], "quantity": 1},
        )
        assert cart_res.status_code == 400
