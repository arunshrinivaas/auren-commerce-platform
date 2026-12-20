"""Catalog query services for categories, collections, and products."""

import math
from pathlib import Path
from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Category,
    Collection,
    Department,
    Product,
    ProductImage,
    ProductVariant,
)
from app.commerce.schemas import (
    CategoryOut,
    CollectionDetailOut,
    CollectionOut,
    PaginatedProductsOut,
    ProductColorOut,
    ProductDetailOut,
    ProductImageOut,
    ProductListItemOut,
    ProductVariantOut,
)


PUBLIC_VISIBLE_STATUSES = ("APPROVED", "COMING_SOON")
FRONTEND_PUBLIC_DIR = Path(__file__).resolve().parents[4] / "frontend" / "public"


def _is_valid_public_image_path(image_path: str | None) -> bool:
    """Return True when image_path is a safe, non-empty public path backed by an existing file."""
    if not image_path or not image_path.strip():
        return False
    normalized = image_path.strip()
    if not normalized.startswith("/") or ".." in Path(normalized).parts:
        return False
    if not FRONTEND_PUBLIC_DIR.is_dir():
        return True
    target = (FRONTEND_PUBLIC_DIR / normalized.lstrip("/")).resolve()
    try:
        target.relative_to(FRONTEND_PUBLIC_DIR.resolve())
    except ValueError:
        return False
    return target.is_file()


def _image_readiness_rank_expr():
    """SQL expression ranking image-ready products (0) before Coming Soon products (1)."""
    has_primary = (
        select(ProductImage.id)
        .where(
            ProductImage.product_id == Product.id,
            ProductImage.is_primary.is_(True),
            ProductImage.image_path.is_not(None),
            func.length(func.trim(ProductImage.image_path)) > 0,
        )
        .exists()
    )
    return case((has_primary, 0), else_=1)


class ResourceNotFoundError(Exception):
    """Raised when a requested catalog resource does not exist."""


def _serialize_product_list_item(product: Product) -> ProductListItemOut:
    active_variants = [v for v in product.variants if v.is_active]
    colors_seen: dict[str, str] = {}
    sizes_seen: list[str] = []
    in_stock = False

    for variant in active_variants:
        if variant.color_name not in colors_seen:
            colors_seen[variant.color_name] = variant.color_hex
        if variant.size not in sizes_seen:
            sizes_seen.append(variant.size)
        if variant.stock_quantity > 0:
            in_stock = True

    primary_img = next((img for img in product.images if img.is_primary), None)
    if primary_img is None and product.images:
        primary_img = product.images[0]

    image_is_ready = bool(
        primary_img is not None and _is_valid_public_image_path(primary_img.image_path)
    )
    image_readiness = "READY" if image_is_ready else "COMING_SOON"

    is_coming_soon = product.approval_status == "COMING_SOON"
    is_purchasable = bool(
        product.is_active and product.approval_status == "APPROVED" and in_stock
    )
    if not product.is_active or product.approval_status not in PUBLIC_VISIBLE_STATUSES:
        availability_state = "INACTIVE"
    elif is_purchasable:
        availability_state = "AVAILABLE"
    else:
        availability_state = "UNAVAILABLE"

    return ProductListItemOut(
        id=product.id,
        slug=product.slug,
        sku_prefix=product.sku_prefix,
        name=product.name,
        subtitle=product.subtitle,
        price_paise=product.price_paise,
        currency=product.currency,
        category_slug=product.category.slug,
        category_name=product.category.name,
        department_slug=product.department.slug if product.department else "clothing",
        department_name=product.department.name if product.department else "AUREN Clothing",
        collection_slug=product.collection.slug if product.collection else None,
        collection_name=product.collection.name if product.collection else None,
        approval_status=product.approval_status,
        availability_state=availability_state,
        image_readiness=image_readiness,
        is_purchasable=is_purchasable,
        is_coming_soon=is_coming_soon,
        provenance_label=(
            "By Enquiry"
            if is_coming_soon
            else None
        ),
        is_new_arrival=product.is_new_arrival,
        is_featured=product.is_featured,
        in_stock=in_stock,
        available_colors=[
            ProductColorOut(name=name, hex=hex_code)
            for name, hex_code in colors_seen.items()
        ],
        available_sizes=sizes_seen,
        primary_image=(
            ProductImageOut.model_validate(primary_img)
            if image_is_ready and primary_img is not None
            else None
        ),
    )


def _serialize_product_detail(product: Product) -> ProductDetailOut:
    base = _serialize_product_list_item(product)
    variants_out = [
        ProductVariantOut(
            id=v.id,
            sku=v.sku,
            color_name=v.color_name,
            color_hex=v.color_hex,
            size=v.size,
            stock_quantity=v.stock_quantity,
            in_stock=v.stock_quantity > 0,
            effective_price_paise=(
                v.price_override_paise
                if v.price_override_paise is not None
                else product.price_paise
            ),
        )
        for v in product.variants
        if v.is_active
    ]
    return ProductDetailOut(
        **base.model_dump(),
        description=product.description,
        fabric_and_care=product.fabric_and_care,
        fit_notes=product.fit_notes,
        images=[ProductImageOut.model_validate(img) for img in product.images],
        variants=variants_out,
    )


async def list_categories(
    session: AsyncSession,
    *,
    department: str | None = None,
) -> list[CategoryOut]:
    """Return categories ordered by display_order with publicly visible product counts."""
    stmt = (
        select(Category, Department, func.count(Product.id).label("product_count"))
        .join(Department, Category.department_id == Department.id)
        .outerjoin(
            Product,
            (Product.category_id == Category.id)
            & (Product.is_active.is_(True))
            & (Product.approval_status.in_(PUBLIC_VISIBLE_STATUSES)),
        )
        .group_by(Category.id, Department.id)
        .order_by(Department.display_order.asc(), Category.display_order.asc(), Category.name.asc())
    )
    if department:
        stmt = stmt.where(Department.slug == department)
    rows = (await session.execute(stmt)).all()
    return [
        CategoryOut(
            id=cat.id,
            slug=cat.slug,
            name=cat.name,
            description=cat.description,
            display_order=cat.display_order,
            department_slug=dept.slug,
            department_name=dept.name,
            product_count=count,
        )
        for cat, dept, count in rows
    ]


async def list_collections(session: AsyncSession) -> list[CollectionOut]:
    """Return all collections ordered by display_order."""
    stmt = select(Collection).order_by(
        Collection.display_order.asc(), Collection.name.asc()
    )
    collections = (await session.scalars(stmt)).all()
    return [CollectionOut.model_validate(c) for c in collections]


async def get_collection_by_slug(
    session: AsyncSession, slug: str
) -> CollectionDetailOut:
    """Return a collection and its active products."""
    collection = await session.scalar(
        select(Collection).where(Collection.slug == slug)
    )
    if collection is None:
        raise ResourceNotFoundError(f"Collection '{slug}' not found.")

    prod_stmt = (
        select(Product)
        .where(
            Product.collection_id == collection.id,
            Product.is_active.is_(True),
            Product.approval_status.in_(PUBLIC_VISIBLE_STATUSES),
        )
        .options(
            selectinload(Product.department),
            selectinload(Product.category),
            selectinload(Product.collection),
            selectinload(Product.images),
            selectinload(Product.variants),
        )
        .order_by(_image_readiness_rank_expr().asc(), Product.created_at.desc(), Product.id.asc())
    )
    products = (await session.scalars(prod_stmt)).all()
    return CollectionDetailOut(
        collection=CollectionOut.model_validate(collection),
        products=[_serialize_product_list_item(p) for p in products],
    )


async def list_products(
    session: AsyncSession,
    *,
    department: str | None = None,
    category: str | None = None,
    collection: str | None = None,
    new_arrival: bool | None = None,
    ready_to_ship: bool | None = None,
    size: str | None = None,
    color: str | None = None,
    q: str | None = None,
    sort: str = "newest",
    page: int = 1,
    page_size: int = 12,
) -> PaginatedProductsOut:
    """Filter, sort, and paginate active products."""
    stmt = select(Product).where(
        Product.is_active.is_(True),
        Product.approval_status.in_(PUBLIC_VISIBLE_STATUSES),
    )

    if department:
        stmt = stmt.join(Product.department).where(Department.slug == department)

    if category:
        stmt = stmt.join(Product.category).where(Category.slug == category)

    if collection:
        stmt = stmt.join(Product.collection).where(Collection.slug == collection)

    if new_arrival is not None:
        stmt = stmt.where(Product.is_new_arrival.is_(new_arrival))

    if ready_to_ship:
        stmt = stmt.where(Product.approval_status == "APPROVED")

    if size or color or ready_to_ship:
        variant_filters = [
            ProductVariant.product_id == Product.id,
            ProductVariant.is_active.is_(True),
        ]
        if ready_to_ship:
            variant_filters.append(ProductVariant.stock_quantity > 0)
        if size:
            variant_filters.append(func.lower(ProductVariant.size) == size.strip().lower())
        if color:
            variant_filters.append(
                func.lower(ProductVariant.color_name) == color.strip().lower()
            )
        stmt = stmt.where(select(ProductVariant.id).where(*variant_filters).exists())

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Product.name.ilike(pattern),
                Product.subtitle.ilike(pattern),
                Product.description.ilike(pattern),
            )
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = int((await session.scalar(count_stmt)) or 0)

    readiness_rank = _image_readiness_rank_expr()
    if sort == "price_asc":
        stmt = stmt.order_by(
            readiness_rank.asc(),
            Product.price_paise.asc(),
            Product.created_at.desc(),
            Product.id.asc(),
        )
    elif sort == "price_desc":
        stmt = stmt.order_by(
            readiness_rank.asc(),
            Product.price_paise.desc(),
            Product.created_at.desc(),
            Product.id.asc(),
        )
    else:
        stmt = stmt.order_by(
            readiness_rank.asc(),
            Product.created_at.desc(),
            Product.name.asc(),
            Product.id.asc(),
        )

    offset = (page - 1) * page_size
    stmt = (
        stmt.offset(offset)
        .limit(page_size)
        .options(
            selectinload(Product.department),
            selectinload(Product.category),
            selectinload(Product.collection),
            selectinload(Product.images),
            selectinload(Product.variants),
        )
    )
    products = (await session.scalars(stmt)).all()
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

    return PaginatedProductsOut(
        items=[_serialize_product_list_item(p) for p in products],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


async def get_product_by_slug(
    session: AsyncSession, slug: str
) -> ProductDetailOut:
    """Return full product details including images and variants."""
    stmt = (
        select(Product)
        .where(
            Product.slug == slug,
            Product.is_active.is_(True),
            Product.approval_status.in_(PUBLIC_VISIBLE_STATUSES),
        )
        .options(
            selectinload(Product.department),
            selectinload(Product.category),
            selectinload(Product.collection),
            selectinload(Product.images),
            selectinload(Product.variants),
        )
    )
    product = await session.scalar(stmt)
    if product is None:
        raise ResourceNotFoundError(f"Product '{slug}' not found.")
    return _serialize_product_detail(product)
