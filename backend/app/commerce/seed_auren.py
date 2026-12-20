"""Idempotent seed script for the AUREN menswear commerce database."""

import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import AsyncSessionLocal, init_commerce_db
from app.commerce.models import (
    Category,
    Collection,
    Department,
    MembershipTier,
    Product,
    ProductImage,
    ProductVariant,
)
from app.commerce.models.department import DEFAULT_DEPARTMENTS
from app.commerce.models.membership import DEFAULT_MEMBERSHIP_TIERS

CATEGORIES = [
    {
        "slug": "shirts",
        "name": "Shirts",
        "description": "Crisp poplin, brushed twill, and relaxed overshirts cut with architectural precision.",
        "display_order": 1,
    },
    {
        "slug": "t-shirts",
        "name": "T-shirts",
        "description": "Heavyweight organic cotton jersey tees engineered for drape and longevity.",
        "display_order": 2,
    },
    {
        "slug": "trousers",
        "name": "Trousers",
        "description": "Pleated wool-blend and structured cotton trousers with clean, elongated lines.",
        "display_order": 3,
    },
    {
        "slug": "denim",
        "name": "Denim",
        "description": "Selvedge and garment-dyed denim in tailored straight and relaxed silhouettes.",
        "display_order": 4,
    },
    {
        "slug": "outerwear",
        "name": "Outerwear",
        "description": "Unlined coats, cropped blousons, and weather-resistant technical layers.",
        "display_order": 5,
    },
    {
        "slug": "knitwear",
        "name": "Knitwear",
        "description": "Fine-gauge merino and textured cotton knits designed for year-round layering.",
        "display_order": 6,
    },
    {
        "slug": "accessories",
        "name": "Accessories",
        "description": "Full-grain leather goods, tonal scarves, and considered everyday objects.",
        "display_order": 7,
    },
]

COLLECTIONS = [
    {
        "slug": "architectural-essentials",
        "name": "Architectural Essentials",
        "subtitle": "Foundational silhouettes in restrained neutral tones.",
        "editorial_copy": (
            "Built around proportion, weight, and negative space. Architectural Essentials "
            "distills the daily uniform into clean-lined garments that hold their structure "
            "from morning studio hours into evening."
        ),
        "hero_image_path": None,
        "is_featured": True,
        "display_order": 1,
    },
    {
        "slug": "tailored-form",
        "name": "Tailored Form",
        "subtitle": "Soft-shouldered tailoring and fluid wool trousers.",
        "editorial_copy": (
            "Unstructured tailoring designed for movement without sacrificing line. "
            "Dry-hand suiting fabrics and subtle pleating create a composed, modern profile."
        ),
        "hero_image_path": None,
        "is_featured": True,
        "display_order": 2,
    },
    {
        "slug": "everyday-structure",
        "name": "Everyday Structure",
        "subtitle": "Heavyweight jersey, selvedge denim, and utilitarian outerwear.",
        "editorial_copy": (
            "Tactile, durable textiles finished with minimal hardware and concealed seams. "
            "Everyday Structure pairs workwear durability with quiet, contemporary restraint."
        ),
        "hero_image_path": None,
        "is_featured": False,
        "display_order": 3,
    },
]

PRODUCTS = [
    {
        "slug": "boxy-poplin-overshirt",
        "sku_prefix": "AUR-SH-001",
        "name": "Boxy Poplin Overshirt",
        "subtitle": "Crisp high-twist cotton poplin with concealed placket",
        "description": (
            "Cut in a relaxed, boxy silhouette with dropped shoulders and a straight hem. "
            "Finished with matte horn buttons and a clean welt chest pocket."
        ),
        "fabric_and_care": "100% long-staple organic cotton (185 gsm). Machine wash cold, line dry.",
        "fit_notes": "Relaxed architectural fit. Take your usual size for intended volume.",
        "price_paise": 680000,  # INR 6,800
        "category_slug": "shirts",
        "collection_slug": "architectural-essentials",
        "is_new_arrival": True,
        "is_featured": True,
        "colors": [("Warm White", "#F7F6F3"), ("Charcoal", "#252522")],
        "sizes": ["S", "M", "L", "XL"],
        "stock_per_variant": 14,
    },
    {
        "slug": "stand-collar-twill-shirt",
        "sku_prefix": "AUR-SH-002",
        "name": "Stand Collar Twill Shirt",
        "subtitle": "Brushed cotton twill with minimalist mandarin collar",
        "description": (
            "A refined collarless shirt tailored from lightly brushed diagonal twill. "
            "Designed to layer effortlessly under unstructured coats or wear solo."
        ),
        "fabric_and_care": "100% brushed cotton twill. Gentle machine wash at 30°C.",
        "fit_notes": "Tailored straight cut with subtle side-seam gussets.",
        "price_paise": 590000,  # INR 5,900
        "category_slug": "shirts",
        "collection_slug": "tailored-form",
        "is_new_arrival": False,
        "is_featured": False,
        "colors": [("Stone", "#EAE8E2"), ("Black", "#111111")],
        "sizes": ["S", "M", "L", "XL"],
        "stock_per_variant": 12,
    },
    {
        "slug": "heavyweight-jersey-tee",
        "sku_prefix": "AUR-TS-001",
        "name": "Heavyweight Jersey Tee",
        "subtitle": "280 gsm combed cotton with structured rib collar",
        "description": (
            "Knitted from dense 280 gsm organic cotton jersey that drapes cleanly away "
            "from the body without clinging. Finished with a high-retention ribbed neckline."
        ),
        "fabric_and_care": "100% organic combed cotton (280 gsm). Wash cold inside out.",
        "fit_notes": "Boxy contemporary fit with slightly elongated sleeves.",
        "price_paise": 320000,  # INR 3,200
        "category_slug": "t-shirts",
        "collection_slug": "everyday-structure",
        "is_new_arrival": True,
        "is_featured": True,
        "colors": [("Warm White", "#F7F6F3"), ("Charcoal", "#252522"), ("Oxblood", "#792F36")],
        "sizes": ["XS", "S", "M", "L", "XL"],
        "stock_per_variant": 25,
    },
    {
        "slug": "double-pleated-wool-trouser",
        "sku_prefix": "AUR-TR-001",
        "name": "Double-Pleated Wool Trouser",
        "subtitle": "Fluid virgin wool blend with deep front pleats",
        "description": (
            "Tailored with twin forward pleats, an extended tab waistband, and a gentle "
            "taper toward the ankle. Lined to the knee in breathable cupro."
        ),
        "fabric_and_care": "70% virgin wool, 30% recycled polyester. Dry clean only.",
        "fit_notes": "Mid-to-high rise, relaxed through the thigh with a clean drape.",
        "price_paise": 1150000,  # INR 11,500
        "category_slug": "trousers",
        "collection_slug": "tailored-form",
        "is_new_arrival": True,
        "is_featured": True,
        "colors": [("Charcoal", "#252522"), ("Stone", "#EAE8E2")],
        "sizes": ["28", "30", "32", "34", "36"],
        "stock_per_variant": 10,
    },
    {
        "slug": "cropped-drawstring-trouser",
        "sku_prefix": "AUR-TR-002",
        "name": "Cropped Drawstring Trouser",
        "subtitle": "Crisp cotton-nylon technical weave with internal drawcord",
        "description": (
            "An everyday architectural trouser featuring an elasticated back waist, "
            "concealed internal drawcord, and clean ankle-skimming hem."
        ),
        "fabric_and_care": "68% cotton, 32% polyamide. Machine wash cold, steam to finish.",
        "fit_notes": "Relaxed tapered leg.",
        "price_paise": 840000,  # INR 8,400
        "category_slug": "trousers",
        "collection_slug": "everyday-structure",
        "is_new_arrival": False,
        "is_featured": False,
        "colors": [("Black", "#111111"), ("Muted Grey", "#888780")],
        "sizes": ["28", "30", "32", "34"],
        "stock_per_variant": 14,
    },
    {
        "slug": "selvedge-straight-denim",
        "sku_prefix": "AUR-DN-001",
        "name": "Selvedge Straight Denim",
        "subtitle": "13.5 oz Japanese-inspired raw-rinse selvedge",
        "description": (
            "Cut in a classic straight leg from 13.5 oz unwashed-look selvedge denim. "
            "Minimalist tonal stitching and brushed nickel tack buttons."
        ),
        "fabric_and_care": "100% cotton selvedge denim (13.5 oz). Wash sparingly in cold water.",
        "fit_notes": "True straight leg with mid-rise waist.",
        "price_paise": 980000,  # INR 9,800
        "category_slug": "denim",
        "collection_slug": "everyday-structure",
        "is_new_arrival": True,
        "is_featured": False,
        "colors": [("Black", "#111111"), ("Charcoal", "#252522")],
        "sizes": ["28", "30", "32", "34", "36"],
        "stock_per_variant": 12,
    },
    {
        "slug": "unlined-architectural-mac",
        "sku_prefix": "AUR-OW-001",
        "name": "Unlined Architectural Mac",
        "subtitle": "Water-repellent bonded cotton coat with raglan sleeves",
        "description": (
            "A full-length single-breasted macintosh coat engineered with clean raglan "
            "shoulders, concealed storm placket, and deep welt pockets."
        ),
        "fabric_and_care": "100% water-repellent compact cotton gabardine. Spot clean or dry clean.",
        "fit_notes": "Generous cut designed to layer over knitwear or tailoring.",
        "price_paise": 2250000,  # INR 22,500
        "category_slug": "outerwear",
        "collection_slug": "architectural-essentials",
        "is_new_arrival": True,
        "is_featured": True,
        "colors": [("Stone", "#EAE8E2"), ("Black", "#111111")],
        "sizes": ["S", "M", "L", "XL"],
        "stock_per_variant": 8,
    },
    {
        "slug": "cropped-wool-blouson",
        "sku_prefix": "AUR-OW-002",
        "name": "Cropped Wool Blouson",
        "subtitle": "Double-faced melton wool jacket with two-way zip",
        "description": (
            "A structured cropped blouson crafted from double-faced wool melton. "
            "Features a clean point collar and concealed side-entry pockets."
        ),
        "fabric_and_care": "80% wool, 20% polyamide. Dry clean only.",
        "fit_notes": "Boxy cropped length sitting cleanly at the hip.",
        "price_paise": 1890000,  # INR 18,900
        "category_slug": "outerwear",
        "collection_slug": "tailored-form",
        "is_new_arrival": False,
        "is_featured": True,
        "colors": [("Charcoal", "#252522"), ("Oxblood", "#792F36")],
        "sizes": ["S", "M", "L", "XL"],
        "stock_per_variant": 7,
    },
    {
        "slug": "fine-merino-crewneck",
        "sku_prefix": "AUR-KN-001",
        "name": "Fine Merino Crewneck",
        "subtitle": "12-gauge extra-fine merino wool with saddle shoulders",
        "description": (
            "Lightweight yet insulating 12-gauge knit spun from extra-fine merino wool. "
            "Detailed with fashioned saddle-shoulder seams and fine-ribbed cuffs."
        ),
        "fabric_and_care": "100% extra-fine merino wool. Hand wash cold, dry flat.",
        "fit_notes": "Regular tailored fit suitable for standalone wear or under coats.",
        "price_paise": 920000,  # INR 9,200
        "category_slug": "knitwear",
        "collection_slug": "architectural-essentials",
        "is_new_arrival": True,
        "is_featured": False,
        "colors": [("Charcoal", "#252522"), ("Stone", "#EAE8E2"), ("Oxblood", "#792F36")],
        "sizes": ["S", "M", "L", "XL"],
        "stock_per_variant": 15,
    },
    {
        "slug": "minimal-leather-belt",
        "sku_prefix": "AUR-AC-001",
        "name": "Minimal Leather Belt",
        "subtitle": "Vegetable-tanned full-grain calfskin with brushed steel buckle",
        "description": (
            "A 30mm dress-casual belt cut from Italian vegetable-tanned leather with "
            "hand-burnished edges and a solid brushed stainless steel pin buckle."
        ),
        "fabric_and_care": "100% full-grain calfskin leather. Wipe with a dry soft cloth.",
        "fit_notes": "30mm width; adjustable sizing.",
        "price_paise": 450000,  # INR 4,500
        "category_slug": "accessories",
        "collection_slug": "architectural-essentials",
        "is_new_arrival": False,
        "is_featured": False,
        "colors": [("Black", "#111111"), ("Charcoal", "#252522")],
        "sizes": ["OS"],
        "stock_per_variant": 20,
    },
]


async def seed_auren_catalog(session: AsyncSession) -> dict[str, int]:
    """Idempotently seed departments, membership tiers, categories, collections, products, images, and variants."""
    counts = {
        "departments": 0,
        "membership_tiers": 0,
        "categories": 0,
        "collections": 0,
        "products": 0,
        "images": 0,
        "variants": 0,
    }

    for dept_data in DEFAULT_DEPARTMENTS:
        existing_dept = await session.scalar(
            select(Department).where(Department.slug == dept_data["slug"])
        )
        if existing_dept is None:
            session.add(Department(**dept_data))
            await session.flush()
            counts["departments"] += 1

    for tier_data in DEFAULT_MEMBERSHIP_TIERS:
        existing_tier = await session.scalar(
            select(MembershipTier).where(MembershipTier.code == tier_data["code"])
        )
        if existing_tier is None:
            session.add(MembershipTier(**tier_data))
            await session.flush()
            counts["membership_tiers"] += 1

    category_map: dict[str, Category] = {}
    for cat_data in CATEGORIES:
        existing = await session.scalar(
            select(Category).where(Category.slug == cat_data["slug"])
        )
        if existing is None:
            existing = Category(**cat_data)
            session.add(existing)
            await session.flush()
            counts["categories"] += 1
        category_map[cat_data["slug"]] = existing

    collection_map: dict[str, Collection] = {}
    for col_data in COLLECTIONS:
        existing = await session.scalar(
            select(Collection).where(Collection.slug == col_data["slug"])
        )
        if existing is None:
            existing = Collection(**col_data)
            session.add(existing)
            await session.flush()
            counts["collections"] += 1
        collection_map[col_data["slug"]] = existing

    for prod_data in PRODUCTS:
        product = await session.scalar(
            select(Product).where(Product.slug == prod_data["slug"])
        )
        if product is None:
            product = Product(
                slug=prod_data["slug"],
                sku_prefix=prod_data["sku_prefix"],
                name=prod_data["name"],
                subtitle=prod_data["subtitle"],
                description=prod_data["description"],
                fabric_and_care=prod_data["fabric_and_care"],
                fit_notes=prod_data["fit_notes"],
                price_paise=prod_data["price_paise"],
                currency="INR",
                category_id=category_map[prod_data["category_slug"]].id,
                collection_id=collection_map[prod_data["collection_slug"]].id,
                is_new_arrival=prod_data["is_new_arrival"],
                is_featured=prod_data["is_featured"],
                is_active=True,
                approval_status="APPROVED",
            )
            session.add(product)
            await session.flush()
            counts["products"] += 1

        # Seed image metadata slot with image_path=None until real local assets are added.
        existing_img = await session.scalar(
            select(ProductImage).where(
                ProductImage.product_id == product.id,
                ProductImage.display_order == 0,
            )
        )
        if existing_img is None:
            session.add(
                ProductImage(
                    product_id=product.id,
                    image_path=None,
                    alt_text=f"AUREN {prod_data['name']} — {prod_data['subtitle']}",
                    color_name=prod_data["colors"][0][0],
                    display_order=0,
                    is_primary=True,
                )
            )
            counts["images"] += 1

        for color_name, color_hex in prod_data["colors"]:
            color_code = "".join(ch for ch in color_name.upper() if ch.isalnum())[:3]
            for size in prod_data["sizes"]:
                sku = f"{prod_data['sku_prefix']}-{color_code}-{size}"
                existing_variant = await session.scalar(
                    select(ProductVariant).where(ProductVariant.sku == sku)
                )
                if existing_variant is None:
                    session.add(
                        ProductVariant(
                            product_id=product.id,
                            sku=sku,
                            color_name=color_name,
                            color_hex=color_hex,
                            size=size,
                            stock_quantity=prod_data["stock_per_variant"],
                            is_active=True,
                        )
                    )
                    counts["variants"] += 1

    await session.commit()
    return counts


async def main() -> None:
    """Initialize auren_commerce.db and run idempotent catalogue seeding."""
    await init_commerce_db()
    async with AsyncSessionLocal() as session:
        inserted = await seed_auren_catalog(session)
    print("AUREN commerce database initialized and seeded.")
    print("Inserted counts:", inserted)


if __name__ == "__main__":
    asyncio.run(main())
