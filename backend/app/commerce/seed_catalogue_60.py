"""Idempotent seeder for the 50 proposed COMING_SOON products across Clothing, Form, and Rituals.

Preserves all 10 existing APPROVED products, variants, prices, images, and inventory.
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
    CLOTHING_DEPARTMENT_ID,
    DEFAULT_DEPARTMENTS,
    FORM_DEPARTMENT_ID,
    RITUALS_DEPARTMENT_ID,
)

NEW_CATEGORIES = [
    {
        "slug": "underwear",
        "name": "Underwear",
        "description": "Architectural everyday underwear and base layers crafted for breathability and clean trouser lines.",
        "display_order": 8,
        "department_id": FORM_DEPARTMENT_ID,
    },
    {
        "slug": "skincare",
        "name": "Skincare",
        "description": "Private-label daily cleansers, barrier moisturisers, serums, and broad-spectrum UV care.",
        "display_order": 9,
        "department_id": RITUALS_DEPARTMENT_ID,
    },
    {
        "slug": "hair-styling",
        "name": "Hair Styling",
        "description": "Low-shine clays, creams, texture sprays, and water-soluble pomades.",
        "display_order": 10,
        "department_id": RITUALS_DEPARTMENT_ID,
    },
    {
        "slug": "grooming-tools",
        "name": "Grooming Tools",
        "description": "Minimalist anodized beard, body, and precision hair trimmers.",
        "display_order": 11,
        "department_id": RITUALS_DEPARTMENT_ID,
    },
    {
        "slug": "fragrance",
        "name": "Fragrance",
        "description": "Fine-fragrance Eau de Parfum compositions and cabin-ready discovery sets.",
        "display_order": 12,
        "department_id": RITUALS_DEPARTMENT_ID,
    },
    {
        "slug": "body-care",
        "name": "Body Care",
        "description": "Sulfate-free cleansers, dry-touch lotions, and everyday deodorants.",
        "display_order": 13,
        "department_id": RITUALS_DEPARTMENT_ID,
    },
]


def _sku_token(raw: str) -> str:
    cleaned = "".join(ch for ch in raw.upper() if ch.isalnum())
    return cleaned[:6] if cleaned else "STD"


async def seed_catalogue_60(session: AsyncSession) -> dict[str, int]:
    """Idempotently add the 6 new categories and 50 COMING_SOON products."""
    for dept_data in DEFAULT_DEPARTMENTS:
        dept = await session.scalar(select(Department).where(Department.id == dept_data["id"]))
        if dept is None:
            session.add(Department(**dept_data))
    await session.flush()

    dept_by_slug = {
        "clothing": CLOTHING_DEPARTMENT_ID,
        "form": FORM_DEPARTMENT_ID,
        "rituals": RITUALS_DEPARTMENT_ID,
    }

    for cat_data in NEW_CATEGORIES:
        existing_cat = await session.scalar(
            select(Category).where(Category.slug == cat_data["slug"])
        )
        if existing_cat is None:
            session.add(Category(**cat_data))
    await session.flush()

    categories = {
        c.slug: c for c in (await session.scalars(select(Category))).all()
    }

    data_path = Path(__file__).with_name("proposed_catalogue_50.json")
    proposed_items = json.loads(data_path.read_text(encoding="utf-8"))

    created_products = 0
    skipped_existing = 0

    for item in proposed_items:
        existing = await session.scalar(
            select(Product).where(Product.slug == item["slug"])
        )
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
        result = await seed_catalogue_60(session)
        print("Seeded 60-product catalogue:", result)


if __name__ == "__main__":
    asyncio.run(main())
