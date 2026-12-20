"""Recently Viewed Products and Category-Aware Product Comparison service."""

from __future__ import annotations

import json
import re
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Category,
    ComparisonItem,
    Department,
    Product,
    ProductImage,
    RecentlyViewedItem,
)
from app.commerce.schemas.discovery import (
    ComparisonAttributeRowOut,
    ComparisonProductOut,
    ComparisonStateOut,
    DiscoveryProductOut,
    RecentlyViewedStateOut,
)
from app.commerce.services.fit_service import _infer_fit_classification

MAX_RECENTLY_VIEWED = 20
MAX_COMPARISON_ITEMS = 4
_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{24,128}$")
_GUEST_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


class DiscoveryError(Exception):
    """Base error for discovery operations."""


class DiscoveryNotFoundError(DiscoveryError):
    """Raised when a product or item is missing or invalid."""


class DiscoveryLimitError(DiscoveryError):
    """Raised when comparison limit (4 items) is exceeded."""


class DiscoveryRateLimitError(DiscoveryError):
    """Raised when guest mutation rate limit is exceeded."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def generate_discovery_token() -> str:
    return secrets.token_urlsafe(32)


def validate_discovery_token(token: str | None) -> str | None:
    if not token:
        return None
    cleaned = token.strip()
    if _TOKEN_PATTERN.match(cleaned):
        return cleaned
    return None


def check_discovery_guest_rate_limit(
    key: str, *, max_requests: int = 60, window_seconds: int = 60
) -> None:
    now = time.monotonic()
    bucket = _GUEST_RATE_BUCKETS[key]
    cutoff = now - window_seconds
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= max_requests:
        raise DiscoveryRateLimitError(
            "Too many discovery requests. Please wait a moment and try again."
        )
    bucket.append(now)


def reset_discovery_rate_limits_for_testing() -> None:
    _GUEST_RATE_BUCKETS.clear()


async def _get_valid_product(db: AsyncSession, product_id: str) -> Product:
    stmt = select(Product).where(
        Product.id == product_id,
        Product.is_active.is_(True),
        Product.approval_status.in_(("APPROVED", "COMING_SOON")),
    )
    product = (await db.execute(stmt)).scalar_one_or_none()
    if product is None:
        raise DiscoveryNotFoundError("Product not found.")
    return product


def _serialize_discovery_product(
    product: Product, *, viewed_at: datetime | None = None
) -> DiscoveryProductOut:
    sorted_images = sorted(
        product.images or [],
        key=lambda img: (not img.is_primary, img.display_order),
    )
    primary_img: ProductImage | None = sorted_images[0] if sorted_images else None
    in_stock = any(
        v.is_active and v.stock_quantity > 0 for v in (product.variants or [])
    )
    cat: Category | None = product.category
    dept: Department | None = product.department

    return DiscoveryProductOut(
        product_id=product.id,
        slug=product.slug,
        name=product.name,
        subtitle=product.subtitle,
        price_paise=product.price_paise,
        currency=product.currency,
        category_slug=cat.slug if cat else "",
        category_name=cat.name if cat else "",
        department_slug=dept.slug if dept else "clothing",
        is_new_arrival=product.is_new_arrival,
        is_coming_soon=(product.approval_status == "COMING_SOON"),
        in_stock=in_stock,
        primary_image_path=primary_img.image_path if primary_img else None,
        primary_image_alt=primary_img.alt_text if primary_img else product.name,
        viewed_at=viewed_at,
    )


async def _load_recently_viewed(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> list[RecentlyViewedItem]:
    if not customer_id and not guest_token:
        return []
    stmt = (
        select(RecentlyViewedItem)
        .options(
            selectinload(RecentlyViewedItem.product).selectinload(Product.category),
            selectinload(RecentlyViewedItem.product).selectinload(Product.department),
            selectinload(RecentlyViewedItem.product).selectinload(Product.images),
            selectinload(RecentlyViewedItem.product).selectinload(Product.variants),
        )
        .order_by(RecentlyViewedItem.viewed_at.desc())
    )
    if customer_id:
        stmt = stmt.where(RecentlyViewedItem.customer_id == customer_id)
    else:
        stmt = stmt.where(RecentlyViewedItem.guest_token == guest_token)
    return list((await db.execute(stmt)).scalars().unique().all())


def _serialize_recently_viewed(
    rows: list[RecentlyViewedItem], *, is_authenticated: bool
) -> RecentlyViewedStateOut:
    items: list[DiscoveryProductOut] = []
    for row in rows:
        p = row.product
        if (
            p is None
            or not p.is_active
            or p.approval_status not in ("APPROVED", "COMING_SOON")
        ):
            continue
        items.append(_serialize_discovery_product(p, viewed_at=row.viewed_at))
    return RecentlyViewedStateOut(
        is_authenticated=is_authenticated,
        count=len(items),
        items=items[:MAX_RECENTLY_VIEWED],
    )


async def get_recently_viewed(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> RecentlyViewedStateOut:
    rows = await _load_recently_viewed(
        db,
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
    )
    return _serialize_recently_viewed(rows, is_authenticated=bool(customer_id))


async def record_recently_viewed(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
    product_id: str,
) -> tuple[RecentlyViewedStateOut, str | None]:
    effective_guest = None if customer_id else (guest_token or generate_discovery_token())
    await _get_valid_product(db, product_id)

    stmt = select(RecentlyViewedItem).where(RecentlyViewedItem.product_id == product_id)
    if customer_id:
        stmt = stmt.where(RecentlyViewedItem.customer_id == customer_id)
    else:
        stmt = stmt.where(RecentlyViewedItem.guest_token == effective_guest)

    existing = (await db.execute(stmt)).scalar_one_or_none()
    now = _utcnow()
    if existing is not None:
        existing.viewed_at = now
    else:
        db.add(
            RecentlyViewedItem(
                customer_id=customer_id,
                guest_token=None if customer_id else effective_guest,
                product_id=product_id,
                viewed_at=now,
            )
        )
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()

    # Prune beyond MAX_RECENTLY_VIEWED
    all_rows = await _load_recently_viewed(
        db, customer_id=customer_id, guest_token=effective_guest
    )
    for extra in all_rows[MAX_RECENTLY_VIEWED:]:
        await db.delete(extra)
    await db.commit()

    refreshed = await _load_recently_viewed(
        db, customer_id=customer_id, guest_token=effective_guest
    )
    return (
        _serialize_recently_viewed(refreshed, is_authenticated=bool(customer_id)),
        effective_guest,
    )


async def remove_recently_viewed_item(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
    product_id: str,
) -> RecentlyViewedStateOut:
    if not customer_id and not guest_token:
        return RecentlyViewedStateOut(is_authenticated=False, count=0, items=[])

    stmt = select(RecentlyViewedItem).where(RecentlyViewedItem.product_id == product_id)
    if customer_id:
        stmt = stmt.where(RecentlyViewedItem.customer_id == customer_id)
    else:
        stmt = stmt.where(RecentlyViewedItem.guest_token == guest_token)
    rows = (await db.execute(stmt)).scalars().all()
    for row in rows:
        await db.delete(row)
    await db.commit()

    refreshed = await _load_recently_viewed(
        db,
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
    )
    return _serialize_recently_viewed(refreshed, is_authenticated=bool(customer_id))


async def clear_recently_viewed(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> RecentlyViewedStateOut:
    if not customer_id and not guest_token:
        return RecentlyViewedStateOut(is_authenticated=False, count=0, items=[])

    stmt = select(RecentlyViewedItem)
    if customer_id:
        stmt = stmt.where(RecentlyViewedItem.customer_id == customer_id)
    else:
        stmt = stmt.where(RecentlyViewedItem.guest_token == guest_token)
    rows = (await db.execute(stmt)).scalars().all()
    for row in rows:
        await db.delete(row)
    await db.commit()
    return RecentlyViewedStateOut(is_authenticated=bool(customer_id), count=0, items=[])


# ---------------------------------------------------------------------------
# Product Comparison
# ---------------------------------------------------------------------------


def _format_price_inr(price_paise: int, _is_coming_soon: bool = False) -> str:
    rupees = price_paise // 100
    return f"₹{rupees:,}"


def _availability_text(product: Product) -> str:
    if product.approval_status == "COMING_SOON":
        return "Currently unavailable"
    active_variants = [v for v in (product.variants or []) if v.is_active]
    total_stock = sum(v.stock_quantity for v in active_variants)
    if total_stock > 0:
        return "In Stock"
    return "Currently unavailable"


def _unique_sizes(product: Product) -> list[str]:
    seen: list[str] = []
    for v in product.variants or []:
        if v.is_active and v.size not in seen:
            seen.append(v.size)
    return seen


def _unique_colors(product: Product) -> list[str]:
    seen: list[str] = []
    for v in product.variants or []:
        if v.is_active and v.color_name not in seen:
            seen.append(v.color_name)
    return seen


def _extract_material(product: Product) -> str:
    if product.apparel_spec and product.apparel_spec.fabric_composition.strip():
        return product.apparel_spec.fabric_composition.strip()
    if product.object_spec and product.object_spec.material_origin.strip():
        return product.object_spec.material_origin.strip()
    if product.fabric_and_care and product.fabric_and_care.strip():
        return product.fabric_and_care.strip()
    return "Not specified"


def _extract_construction(product: Product) -> str:
    if product.object_spec and product.object_spec.craft_technique.strip():
        return product.object_spec.craft_technique.strip()
    if product.apparel_spec and product.apparel_spec.weave_type.strip():
        return product.apparel_spec.weave_type.strip()
    return "Not specified"


def _extract_fit_label(product: Product) -> str:
    if product.apparel_spec and product.apparel_spec.fit_profile.strip():
        return product.apparel_spec.fit_profile.strip()
    if product.fit_notes and product.fit_notes.strip():
        return product.fit_notes.strip()
    dept_slug = product.department.slug if product.department else "clothing"
    cat_slug = product.category.slug if product.category else ""
    if dept_slug in ("clothing", "form"):
        fit_cls = _infer_fit_classification(product)
        return fit_cls.replace("_", " ").title()
    return "Not specified"


def _extract_ritual_ingredients(product: Product) -> str:
    if product.ritual_spec and product.ritual_spec.key_actives_json:
        try:
            actives = json.loads(product.ritual_spec.key_actives_json)
            if isinstance(actives, list) and actives:
                return ", ".join(str(a) for a in actives)
        except ValueError:
            pass
    return "Not specified"


def _extract_ritual_volume(product: Product) -> str:
    if product.ritual_spec and product.ritual_spec.volume_ml:
        return f"{product.ritual_spec.volume_ml} ml"
    sizes = _unique_sizes(product)
    if sizes:
        return ", ".join(sizes)
    return "Not specified"


def _build_comparison_rows(products: list[Product]) -> tuple[str, list[ComparisonAttributeRowOut]]:
    if not products:
        return ("none", [])

    dept_slugs = {
        (p.department.slug if p.department else "clothing") for p in products
    }
    mode = next(iter(dept_slugs)) if len(dept_slugs) == 1 else "mixed"

    def _row(key: str, label: str, extractor) -> ComparisonAttributeRowOut:
        vals: dict[str, str] = {}
        for p in products:
            vals[p.id] = extractor(p)
        return ComparisonAttributeRowOut(
            key=key,
            label=label,
            values=vals,
            has_differences=len(set(vals.values())) > 1,
        )

    if mode == "clothing":
        rows = [
            _row("material", "Material", _extract_material),
            _row("fit", "Fit", _extract_fit_label),
            _row(
                "pattern",
                "Pattern",
                lambda p: (
                    p.apparel_spec.silhouette.strip()
                    if p.apparel_spec and p.apparel_spec.silhouette.strip()
                    else "Not specified"
                ),
            ),
            _row("sleeve", "Sleeve", lambda p: "Not specified"),
            _row(
                "available_sizes",
                "Available sizes",
                lambda p: ", ".join(_unique_sizes(p)) or "Not specified",
            ),
            _row(
                "price",
                "Price",
                lambda p: _format_price_inr(
                    p.price_paise, p.approval_status == "COMING_SOON"
                ),
            ),
            _row("availability", "Availability", _availability_text),
        ]
    elif mode == "footwear":
        rows = [
            _row("material", "Material", _extract_material),
            _row("construction", "Construction", _extract_construction),
            _row(
                "style",
                "Style",
                lambda p: p.category.name if p.category else "Not specified",
            ),
            _row(
                "available_sizes",
                "Available sizes",
                lambda p: ", ".join(_unique_sizes(p)) or "Not specified",
            ),
            _row(
                "price",
                "Price",
                lambda p: _format_price_inr(
                    p.price_paise, p.approval_status == "COMING_SOON"
                ),
            ),
            _row("availability", "Availability", _availability_text),
        ]
    elif mode == "form":
        rows = [
            _row("fabric", "Fabric", _extract_material),
            _row(
                "cut",
                "Cut",
                lambda p: (
                    p.fit_notes.strip()
                    if p.fit_notes and p.fit_notes.strip()
                    else "Not specified"
                ),
            ),
            _row("construction", "Construction", _extract_construction),
            _row(
                "fit_classification",
                "Fit classification",
                lambda p: _infer_fit_classification(p).title(),
            ),
            _row(
                "available_sizes",
                "Available sizes",
                lambda p: ", ".join(_unique_sizes(p)) or "Not specified",
            ),
            _row(
                "price",
                "Price",
                lambda p: _format_price_inr(
                    p.price_paise, p.approval_status == "COMING_SOON"
                ),
            ),
        ]
    elif mode == "rituals":
        rows = [
            _row(
                "product_type",
                "Product type",
                lambda p: p.category.name if p.category else "Not specified",
            ),
            _row("ingredients", "Ingredients", _extract_ritual_ingredients),
            _row(
                "suitability",
                "Skin/hair suitability",
                lambda p: (
                    p.ritual_spec.skin_type.strip()
                    if p.ritual_spec and p.ritual_spec.skin_type.strip()
                    else "Not specified"
                ),
            ),
            _row("volume", "Volume", _extract_ritual_volume),
            _row(
                "usage_instructions",
                "Usage instructions",
                lambda p: (
                    p.ritual_spec.usage_ritual.strip()
                    if p.ritual_spec and p.ritual_spec.usage_ritual.strip()
                    else "Not specified"
                ),
            ),
            _row(
                "price",
                "Price",
                lambda p: _format_price_inr(
                    p.price_paise, p.approval_status == "COMING_SOON"
                ),
            ),
        ]
    elif mode == "accessories":
        rows = [
            _row("material", "Material", _extract_material),
            _row(
                "dimensions",
                "Dimensions",
                lambda p: (
                    p.object_spec.dimensions_mm.strip()
                    if p.object_spec and p.object_spec.dimensions_mm.strip()
                    else "Not specified"
                ),
            ),
            _row("construction", "Construction", _extract_construction),
            _row(
                "colour",
                "Colour",
                lambda p: ", ".join(_unique_colors(p)) or "Not specified",
            ),
            _row(
                "price",
                "Price",
                lambda p: _format_price_inr(
                    p.price_paise, p.approval_status == "COMING_SOON"
                ),
            ),
            _row("availability", "Availability", _availability_text),
        ]
    else:
        rows = [
            _row(
                "department",
                "Department",
                lambda p: p.department.name if p.department else "Not specified",
            ),
            _row(
                "category",
                "Category",
                lambda p: p.category.name if p.category else "Not specified",
            ),
            _row("material", "Material / Spec", _extract_material),
            _row(
                "available_sizes",
                "Available sizes / options",
                lambda p: ", ".join(_unique_sizes(p)) or "Not specified",
            ),
            _row(
                "price",
                "Price",
                lambda p: _format_price_inr(
                    p.price_paise, p.approval_status == "COMING_SOON"
                ),
            ),
            _row("availability", "Availability", _availability_text),
        ]

    return (mode, rows)


async def _load_comparison_items(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> list[ComparisonItem]:
    if not customer_id and not guest_token:
        return []
    stmt = (
        select(ComparisonItem)
        .options(
            selectinload(ComparisonItem.product).selectinload(Product.category),
            selectinload(ComparisonItem.product).selectinload(Product.department),
            selectinload(ComparisonItem.product).selectinload(Product.images),
            selectinload(ComparisonItem.product).selectinload(Product.variants),
            selectinload(ComparisonItem.product).selectinload(Product.apparel_spec),
            selectinload(ComparisonItem.product).selectinload(Product.ritual_spec),
            selectinload(ComparisonItem.product).selectinload(Product.object_spec),
        )
        .order_by(ComparisonItem.position.asc(), ComparisonItem.created_at.asc())
    )
    if customer_id:
        stmt = stmt.where(ComparisonItem.customer_id == customer_id)
    else:
        stmt = stmt.where(ComparisonItem.guest_token == guest_token)
    return list((await db.execute(stmt)).scalars().unique().all())


def _serialize_comparison(
    rows: list[ComparisonItem], *, is_authenticated: bool
) -> ComparisonStateOut:
    valid_products: list[Product] = []
    out_items: list[ComparisonProductOut] = []
    for row in rows:
        p = row.product
        if (
            p is None
            or not p.is_active
            or p.approval_status not in ("APPROVED", "COMING_SOON")
        ):
            continue
        valid_products.append(p)
        base = _serialize_discovery_product(p)
        out_items.append(
            ComparisonProductOut(
                **base.model_dump(),
                available_sizes=_unique_sizes(p),
                available_colors=_unique_colors(p),
                availability_label=_availability_text(p),
            )
        )

    mode, attr_rows = _build_comparison_rows(valid_products)
    return ComparisonStateOut(
        is_authenticated=is_authenticated,
        count=len(out_items),
        max_items=MAX_COMPARISON_ITEMS,
        department_mode=mode,
        items=out_items,
        rows=attr_rows,
    )


async def get_comparison_state(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> ComparisonStateOut:
    rows = await _load_comparison_items(
        db,
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
    )
    return _serialize_comparison(rows, is_authenticated=bool(customer_id))


async def add_to_comparison(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
    product_id: str,
) -> tuple[ComparisonStateOut, str | None]:
    effective_guest = None if customer_id else (guest_token or generate_discovery_token())
    await _get_valid_product(db, product_id)

    current = await _load_comparison_items(
        db, customer_id=customer_id, guest_token=effective_guest
    )
    if any(c.product_id == product_id for c in current):
        return (
            _serialize_comparison(current, is_authenticated=bool(customer_id)),
            effective_guest,
        )
    if len(current) >= MAX_COMPARISON_ITEMS:
        raise DiscoveryLimitError(
            f"You can compare up to {MAX_COMPARISON_ITEMS} products at a time."
        )

    next_pos = max((c.position for c in current), default=-1) + 1
    db.add(
        ComparisonItem(
            customer_id=customer_id,
            guest_token=None if customer_id else effective_guest,
            product_id=product_id,
            position=next_pos,
        )
    )
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()

    refreshed = await _load_comparison_items(
        db, customer_id=customer_id, guest_token=effective_guest
    )
    return (
        _serialize_comparison(refreshed, is_authenticated=bool(customer_id)),
        effective_guest,
    )


async def remove_from_comparison(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
    product_id: str,
) -> ComparisonStateOut:
    if not customer_id and not guest_token:
        return ComparisonStateOut(
            is_authenticated=False,
            count=0,
            max_items=MAX_COMPARISON_ITEMS,
            department_mode="none",
            items=[],
            rows=[],
        )

    stmt = select(ComparisonItem).where(ComparisonItem.product_id == product_id)
    if customer_id:
        stmt = stmt.where(ComparisonItem.customer_id == customer_id)
    else:
        stmt = stmt.where(ComparisonItem.guest_token == guest_token)
    for row in (await db.execute(stmt)).scalars().all():
        await db.delete(row)
    await db.commit()

    refreshed = await _load_comparison_items(
        db,
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
    )
    return _serialize_comparison(refreshed, is_authenticated=bool(customer_id))


async def clear_comparison(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> ComparisonStateOut:
    if not customer_id and not guest_token:
        return ComparisonStateOut(
            is_authenticated=False,
            count=0,
            max_items=MAX_COMPARISON_ITEMS,
            department_mode="none",
            items=[],
            rows=[],
        )

    stmt = select(ComparisonItem)
    if customer_id:
        stmt = stmt.where(ComparisonItem.customer_id == customer_id)
    else:
        stmt = stmt.where(ComparisonItem.guest_token == guest_token)
    for row in (await db.execute(stmt)).scalars().all():
        await db.delete(row)
    await db.commit()
    return ComparisonStateOut(
        is_authenticated=bool(customer_id),
        count=0,
        max_items=MAX_COMPARISON_ITEMS,
        department_mode="none",
        items=[],
        rows=[],
    )


async def merge_guest_discovery_into_customer(
    db: AsyncSession,
    *,
    customer_id: str,
    guest_token: str | None,
    commit: bool = True,
) -> tuple[int, int]:
    """Transactionally merge guest recently viewed and comparison items into customer."""
    valid_token = validate_discovery_token(guest_token)
    if not valid_token:
        return (0, 0)

    # 1. Merge Recently Viewed
    guest_rv = (
        await db.execute(
            select(RecentlyViewedItem).where(
                RecentlyViewedItem.guest_token == valid_token
            )
        )
    ).scalars().all()
    cust_rv_rows = (
        await db.execute(
            select(RecentlyViewedItem).where(
                RecentlyViewedItem.customer_id == customer_id
            )
        )
    ).scalars().all()
    cust_rv_by_prod = {r.product_id: r for r in cust_rv_rows}
    merged_rv = 0

    for g_item in guest_rv:
        existing = cust_rv_by_prod.get(g_item.product_id)
        if existing is not None:
            if g_item.viewed_at > existing.viewed_at:
                existing.viewed_at = g_item.viewed_at
        else:
            new_row = RecentlyViewedItem(
                customer_id=customer_id,
                guest_token=None,
                product_id=g_item.product_id,
                viewed_at=g_item.viewed_at,
            )
            db.add(new_row)
            cust_rv_by_prod[g_item.product_id] = new_row
            merged_rv += 1
        await db.delete(g_item)

    await db.flush()
    all_cust_rv = (
        await db.execute(
            select(RecentlyViewedItem)
            .where(RecentlyViewedItem.customer_id == customer_id)
            .order_by(RecentlyViewedItem.viewed_at.desc())
        )
    ).scalars().all()
    for extra in all_cust_rv[MAX_RECENTLY_VIEWED:]:
        await db.delete(extra)

    # 2. Merge Comparison (respect MAX_COMPARISON_ITEMS)
    guest_cmp = (
        await db.execute(
            select(ComparisonItem)
            .where(ComparisonItem.guest_token == valid_token)
            .order_by(ComparisonItem.position.asc(), ComparisonItem.created_at.asc())
        )
    ).scalars().all()
    cust_cmp = (
        await db.execute(
            select(ComparisonItem)
            .where(ComparisonItem.customer_id == customer_id)
            .order_by(ComparisonItem.position.asc(), ComparisonItem.created_at.asc())
        )
    ).scalars().all()
    cust_cmp_ids = {c.product_id for c in cust_cmp}
    next_pos = max((c.position for c in cust_cmp), default=-1) + 1
    current_count = len(cust_cmp)
    merged_cmp = 0

    for g_cmp in guest_cmp:
        if (
            g_cmp.product_id not in cust_cmp_ids
            and current_count < MAX_COMPARISON_ITEMS
        ):
            db.add(
                ComparisonItem(
                    customer_id=customer_id,
                    guest_token=None,
                    product_id=g_cmp.product_id,
                    position=next_pos,
                )
            )
            cust_cmp_ids.add(g_cmp.product_id)
            next_pos += 1
            current_count += 1
            merged_cmp += 1
        await db.delete(g_cmp)

    if commit:
        await db.commit()
    else:
        await db.flush()
    return (merged_rv, merged_cmp)
