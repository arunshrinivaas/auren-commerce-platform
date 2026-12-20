"""Seven deterministic, read-only SQL/RAG tools for the AUREN Shopping Concierge."""

from __future__ import annotations

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import Product, ProductImage, ProductReview
from app.commerce.rag.retriever import RetrievedChunk, hybrid_retrieve
from app.commerce.schemas.concierge import ConciergeEvidenceOut, ConciergeProductCard
from app.commerce.schemas.discovery import ComparisonStateOut
from app.commerce.services.discovery_service import _build_comparison_rows, _serialize_discovery_product, _availability_text, _unique_sizes, _unique_colors
from app.commerce.services.fit_service import get_product_fit_guide


class SearchProductsArgs(BaseModel):
    query: str = Field(..., min_length=1, max_length=300)
    department_slug: str | None = Field(default=None, max_length=40)
    in_stock_only: bool = False
    limit: int = Field(default=5, ge=1, le=10)


class ProductSlugArgs(BaseModel):
    slug: str = Field(..., min_length=1, max_length=140)


class CompareProductsArgs(BaseModel):
    slugs: list[str] = Field(..., min_length=1, max_length=4)


def _to_product_card(product: Product) -> ConciergeProductCard:
    sorted_images = sorted(
        product.images or [],
        key=lambda img: (not img.is_primary, img.display_order),
    )
    primary_img: ProductImage | None = sorted_images[0] if sorted_images else None
    active_variants = [v for v in (product.variants or []) if v.is_active]
    in_stock = any(v.stock_quantity > 0 for v in active_variants)
    sizes: list[str] = []
    colors: list[str] = []
    for v in active_variants:
        if v.size not in sizes:
            sizes.append(v.size)
        if v.color_name not in colors:
            colors.append(v.color_name)

    return ConciergeProductCard(
        product_id=product.id,
        slug=product.slug,
        name=product.name,
        subtitle=product.subtitle,
        department_slug=product.department.slug if product.department else "clothing",
        category_name=product.category.name if product.category else "",
        price_paise=product.price_paise,
        currency=product.currency,
        is_coming_soon=(product.approval_status == "COMING_SOON"),
        in_stock=in_stock,
        available_sizes=sizes,
        available_colors=colors,
        primary_image_path=primary_img.image_path if primary_img else None,
        primary_image_alt=primary_img.alt_text if primary_img else product.name,
    )


def _chunk_to_evidence(c: RetrievedChunk) -> ConciergeEvidenceOut:
    return ConciergeEvidenceOut(
        chunk_id=c.chunk_id,
        product_slug=c.product_slug,
        doc_type=c.doc_type,
        title=c.title,
        snippet=c.content[:280],
        score=c.score,
        source_table=c.source_table,
        source_id=c.source_id,
    )


async def tool_search_products(
    db: AsyncSession, args: SearchProductsArgs
) -> tuple[list[ConciergeProductCard], list[ConciergeEvidenceOut]]:
    chunks = await hybrid_retrieve(
        db,
        query=args.query,
        limit=args.limit * 2,
        department_slug=args.department_slug,
        in_stock_only=args.in_stock_only,
    )
    if not chunks:
        return ([], [])

    seen_slugs: list[str] = []
    for c in chunks:
        if c.product_slug not in seen_slugs:
            seen_slugs.append(c.product_slug)
        if len(seen_slugs) >= args.limit:
            break

    prod_rows = (
        await db.execute(
            select(Product)
            .options(
                selectinload(Product.department),
                selectinload(Product.category),
                selectinload(Product.images),
                selectinload(Product.variants),
            )
            .where(
                Product.slug.in_(seen_slugs),
                Product.is_active.is_(True),
                Product.approval_status.in_(("APPROVED", "COMING_SOON")),
            )
        )
    ).scalars().unique().all()
    by_slug = {p.slug: p for p in prod_rows}

    cards = [_to_product_card(by_slug[s]) for s in seen_slugs if s in by_slug]
    evidence = [_chunk_to_evidence(c) for c in chunks[:5]]
    return (cards, evidence)


async def tool_get_product_details(
    db: AsyncSession, args: ProductSlugArgs
) -> tuple[Product | None, ConciergeProductCard | None]:
    prod = (
        await db.execute(
            select(Product)
            .options(
                selectinload(Product.department),
                selectinload(Product.category),
                selectinload(Product.images),
                selectinload(Product.variants),
                selectinload(Product.apparel_spec),
                selectinload(Product.ritual_spec),
                selectinload(Product.object_spec),
            )
            .where(
                Product.slug == args.slug,
                Product.is_active.is_(True),
                Product.approval_status.in_(("APPROVED", "COMING_SOON")),
            )
        )
    ).scalar_one_or_none()
    if prod is None:
        return (None, None)
    return (prod, _to_product_card(prod))


async def tool_get_product_availability(
    db: AsyncSession, args: ProductSlugArgs
) -> dict | None:
    prod, _ = await tool_get_product_details(db, args)
    if prod is None:
        return None
    variants = [v for v in (prod.variants or []) if v.is_active]
    in_stock_sizes: list[str] = []
    out_of_stock_sizes: list[str] = []
    for v in variants:
        if v.stock_quantity > 0 and v.size not in in_stock_sizes:
            in_stock_sizes.append(v.size)
        elif v.stock_quantity <= 0 and v.size not in out_of_stock_sizes:
            out_of_stock_sizes.append(v.size)
    return {
        "slug": prod.slug,
        "name": prod.name,
        "is_coming_soon": prod.approval_status == "COMING_SOON",
        "in_stock": len(in_stock_sizes) > 0,
        "in_stock_sizes": in_stock_sizes,
        "out_of_stock_sizes": [s for s in out_of_stock_sizes if s not in in_stock_sizes],
        "price_paise": prod.price_paise,
    }


async def tool_get_product_fit_guidance(
    db: AsyncSession, args: ProductSlugArgs
) -> dict | None:
    try:
        guide = await get_product_fit_guide(db, args.slug)
        return guide.model_dump()
    except Exception:
        return None


async def tool_compare_products(
    db: AsyncSession, args: CompareProductsArgs
) -> tuple[ComparisonStateOut | None, list[ConciergeProductCard]]:
    prods = (
        await db.execute(
            select(Product)
            .options(
                selectinload(Product.department),
                selectinload(Product.category),
                selectinload(Product.images),
                selectinload(Product.variants),
                selectinload(Product.apparel_spec),
                selectinload(Product.ritual_spec),
                selectinload(Product.object_spec),
            )
            .where(
                Product.slug.in_(args.slugs[:4]),
                Product.is_active.is_(True),
                Product.approval_status.in_(("APPROVED", "COMING_SOON")),
            )
        )
    ).scalars().unique().all()
    if not prods:
        return (None, [])

    by_slug = {p.slug: p for p in prods}
    ordered = [by_slug[s] for s in args.slugs if s in by_slug]
    mode, rows = _build_comparison_rows(ordered)
    from app.commerce.schemas.discovery import ComparisonProductOut

    cmp_items = [
        ComparisonProductOut(
            **_serialize_discovery_product(p).model_dump(),
            available_sizes=_unique_sizes(p),
            available_colors=_unique_colors(p),
            availability_label=_availability_text(p),
        )
        for p in ordered
    ]
    state = ComparisonStateOut(
        is_authenticated=False,
        count=len(cmp_items),
        max_items=4,
        department_mode=mode,
        items=cmp_items,
        rows=rows,
    )
    return (state, [_to_product_card(p) for p in ordered])


async def tool_get_published_review_insights(
    db: AsyncSession, args: ProductSlugArgs
) -> dict | None:
    prod, _ = await tool_get_product_details(db, args)
    if prod is None:
        return None
    agg = (
        await db.execute(
            select(
                func.count(ProductReview.id),
                func.avg(ProductReview.rating),
            ).where(
                ProductReview.product_id == prod.id,
                ProductReview.status == "PUBLISHED",
                ProductReview.review_origin == "CUSTOMER",
                ProductReview.is_demo.is_(False),
            )
        )
    ).one()
    count = int(agg[0] or 0)
    avg = round(float(agg[1]), 2) if agg[1] is not None else None
    return {
        "slug": prod.slug,
        "name": prod.name,
        "is_coming_soon": prod.approval_status == "COMING_SOON",
        "review_count": count,
        "average_rating": avg,
    }


async def tool_get_related_products(
    db: AsyncSession, args: ProductSlugArgs, limit: int = 4
) -> list[ConciergeProductCard]:
    prod, _ = await tool_get_product_details(db, args)
    if prod is None:
        return []
    related = (
        await db.execute(
            select(Product)
            .options(
                selectinload(Product.department),
                selectinload(Product.category),
                selectinload(Product.images),
                selectinload(Product.variants),
            )
            .where(
                Product.id != prod.id,
                Product.department_id == prod.department_id,
                Product.is_active.is_(True),
                Product.approval_status.in_(("APPROVED", "COMING_SOON")),
            )
            .order_by(Product.approval_status.asc(), Product.is_new_arrival.desc())
            .limit(limit)
        )
    ).scalars().unique().all()
    return [_to_product_card(p) for p in related]
