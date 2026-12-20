"""Milestone 5 functional integrity tests for variant-matched cart images and API contracts."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.commerce.models import Product, ProductImage, ProductVariant


@pytest.mark.asyncio
async def test_cart_returns_color_matched_product_image(
    client: AsyncClient, test_session_factory
) -> None:
    """Adding a specific colour variant to cart returns that colour's image when present."""
    async with test_session_factory() as session:
        product = await session.scalar(
            select(Product).where(Product.slug == "boxy-poplin-overshirt")
        )
        assert product is not None
        variants = (
            await session.scalars(
                select(ProductVariant).where(ProductVariant.product_id == product.id)
            )
        ).all()
        warm_white_var = next(v for v in variants if v.color_name == "Warm White")
        charcoal_var = next(v for v in variants if v.color_name == "Charcoal")

        session.add_all(
            [
                ProductImage(
                    product_id=product.id,
                    image_path="/images/products/boxy-poplin-overshirt/front.jpg",
                    alt_text="Warm White Overshirt",
                    color_name="Warm White",
                    display_order=0,
                    is_primary=True,
                ),
                ProductImage(
                    product_id=product.id,
                    image_path="/images/products/boxy-poplin-overshirt/charcoal-test.jpg",
                    alt_text="Charcoal Overshirt",
                    color_name="Charcoal",
                    display_order=1,
                    is_primary=False,
                ),
            ]
        )
        await session.commit()
        ww_id = warm_white_var.id
        ch_id = charcoal_var.id

    res1 = await client.post(
        "/api/v1/cart/items", json={"variant_id": ww_id, "quantity": 1}
    )
    assert res1.status_code == 200
    session_token = res1.headers.get("x-cart-session")
    assert session_token

    res2 = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": ch_id, "quantity": 1},
        headers={"X-Cart-Session": session_token},
    )
    assert res2.status_code == 200
    items = res2.json()["items"]
    by_vid = {item["variant_id"]: item for item in items}
    assert (
        by_vid[ww_id]["image_path"]
        == "/images/products/boxy-poplin-overshirt/front.jpg"
    )
    assert (
        by_vid[ch_id]["image_path"]
        == "/images/products/boxy-poplin-overshirt/charcoal-test.jpg"
    )
