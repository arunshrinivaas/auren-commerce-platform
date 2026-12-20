"""Idempotent seeder for the 40 proposed Footwear & Accessories products (expanding catalogue to 100).

Preserves all 60 existing products (10 APPROVED + 50 COMING_SOON), variants, prices, images, and inventory.
Never creates fake stock (all proposed variants have stock_quantity=0).
"""

import asyncio
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import AsyncSessionLocal, init_commerce_db
from app.commerce.models import Category, Department, Product, ProductVariant
from app.commerce.models.department import (
    ACCESSORIES_DEPARTMENT_ID,
    DEFAULT_DEPARTMENTS,
    FOOTWEAR_DEPARTMENT_ID,
)

NEW_CATEGORIES = [
    ("sneakers", "Sneakers", 14, FOOTWEAR_DEPARTMENT_ID),
    ("loafers-and-derbies", "Loafers & Dress Shoes", 15, FOOTWEAR_DEPARTMENT_ID),
    ("boots-and-sandals", "Boots & Sandals", 16, FOOTWEAR_DEPARTMENT_ID),
    ("jewellery", "Jewellery", 17, ACCESSORIES_DEPARTMENT_ID),
    ("bags-and-carry", "Bags & Carry", 18, ACCESSORIES_DEPARTMENT_ID),
    ("eyewear", "Eyewear", 19, ACCESSORIES_DEPARTMENT_ID),
    ("leather-objects", "Leather Objects", 20, ACCESSORIES_DEPARTMENT_ID),
    ("everyday-accessories", "Everyday Accessories", 21, ACCESSORIES_DEPARTMENT_ID),
]


def _sku_token(raw: str) -> str:
    cleaned = "".join(ch for ch in raw.upper() if ch.isalnum())
    return cleaned[:6] if cleaned else "STD"


async def seed_catalogue_100(session: AsyncSession) -> dict[str, int]:
    """Idempotently add Footwear & Accessories departments, 8 categories, and 40 COMING_SOON products."""
    for dept_data in DEFAULT_DEPARTMENTS:
        dept = await session.scalar(select(Department).where(Department.id == dept_data["id"]))
        if dept is None:
            session.add(Department(**dept_data))
    await session.flush()

    data_path = Path(__file__).with_name("proposed_catalogue_40.json")
    payload = json.loads(data_path.read_text(encoding="utf-8"))
    cat_descs = payload["categories"]

    for slug, name, display_order, dept_id in NEW_CATEGORIES:
        existing_cat = await session.scalar(select(Category).where(Category.slug == slug))
        if existing_cat is None:
            session.add(
                Category(
                    slug=slug,
                    name=name,
                    description=cat_descs.get(slug, ""),
                    display_order=display_order,
                    department_id=dept_id,
                )
            )
    await session.flush()

    categories = {c.slug: c for c in (await session.scalars(select(Category))).all()}
    dept_by_slug = {
        "footwear": FOOTWEAR_DEPARTMENT_ID,
        "accessories": ACCESSORIES_DEPARTMENT_ID,
    }

    created_products = 0
    skipped_existing = 0

    for item in payload["items"]:
        existing = await session.scalar(select(Product).where(Product.slug == item["slug"]))
        if existing is not None:
            skipped_existing += 1
            continue

        cat = categories[item["category_slug"]]
        dept_id = dept_by_slug[item["department_slug"]]

        product = Product(
            slug=item["slug"],
            sku_prefix=item["sku_prefix"],
            name=item["name"],
            subtitle=item["subtitle"],
            description=item["description"],
            fabric_and_care=item["fabric_and_care"],
            fit_notes=item["fit_notes"],
            price_paise=item["price_paise"],
            currency="INR",
            category_id=cat.id,
            collection_id=None,
            department_id=dept_id,
            fulfillment_mode="READY_TO_WEAR",
            required_membership_tier="STANDARD",
            approval_status="COMING_SOON",
            is_new_arrival=False,
            is_featured=False,
            is_active=True,
        )
        session.add(product)
        await session.flush()

        for color_name, color_hex in item["colors"]:
            c_tok = _sku_token(color_name)[:3]
            for size in item["sizes"]:
                s_tok = _sku_token(size)
                sku = f"{item['sku_prefix']}-{c_tok}-{s_tok}"
                session.add(
                    ProductVariant(
                        product_id=product.id,
                        sku=sku,
                        color_name=color_name,
                        color_hex=color_hex,
                        size=size,
                        stock_quantity=0,
                        is_active=True,
                    )
                )

        created_products += 1

    await session.commit()
    return {
        "created_products": created_products,
        "skipped_existing": skipped_existing,
    }


async def main() -> None:
    await init_commerce_db()
    async with AsyncSessionLocal() as session:
        result = await seed_catalogue_100(session)
        print("Seeded 100-product catalogue:", result)


if __name__ == "__main__":
    asyncio.run(main())
