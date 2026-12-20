"""Wishlist and Saved Collections domain service."""

from __future__ import annotations

import re
import secrets
import time
from collections import defaultdict, deque

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Category,
    Department,
    Product,
    ProductImage,
    ProductVariant,
    SavedCollection,
    SavedCollectionItem,
)
from app.commerce.schemas.wishlist import (
    SavedCollectionOut,
    WishlistCountOut,
    WishlistProductOut,
    WishlistStateOut,
)

DEFAULT_WISHLIST_NAME = "Wishlist"
_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{24,128}$")

# Sliding-window in-memory rate limit buckets for guest mutations.
_GUEST_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


class WishlistError(Exception):
    """Base error for wishlist operations."""


class WishlistNotFoundError(WishlistError):
    """Raised when a product or collection is missing or not owned by caller."""


class WishlistValidationError(WishlistError):
    """Raised for invalid collection mutations."""


class WishlistConflictError(WishlistError):
    """Raised when a collection name conflicts with an existing one."""


class WishlistRateLimitError(WishlistError):
    """Raised when guest mutation rate limit is exceeded."""


def generate_guest_token() -> str:
    """Generate a high-entropy opaque guest wishlist token."""
    return secrets.token_urlsafe(32)


def validate_guest_token(token: str | None) -> str | None:
    """Return normalized token if valid opaque format, else None."""
    if not token:
        return None
    cleaned = token.strip()
    if _TOKEN_PATTERN.match(cleaned):
        return cleaned
    return None


def check_guest_rate_limit(
    key: str, *, max_requests: int = 60, window_seconds: int = 60
) -> None:
    """Enforce sliding-window rate limit for guest wishlist mutations."""
    now = time.monotonic()
    bucket = _GUEST_RATE_BUCKETS[key]
    cutoff = now - window_seconds
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= max_requests:
        raise WishlistRateLimitError(
            "Too many wishlist requests. Please wait a moment and try again."
        )
    bucket.append(now)


def reset_rate_limits_for_testing() -> None:
    """Clear in-memory rate limit state (used in automated tests)."""
    _GUEST_RATE_BUCKETS.clear()


async def _load_collections(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> list[SavedCollection]:
    if not customer_id and not guest_token:
        return []
    stmt = (
        select(SavedCollection)
        .options(
            selectinload(SavedCollection.items)
            .selectinload(SavedCollectionItem.product)
            .selectinload(Product.category),
            selectinload(SavedCollection.items)
            .selectinload(SavedCollectionItem.product)
            .selectinload(Product.department),
            selectinload(SavedCollection.items)
            .selectinload(SavedCollectionItem.product)
            .selectinload(Product.images),
            selectinload(SavedCollection.items)
            .selectinload(SavedCollectionItem.product)
            .selectinload(Product.variants),
        )
        .order_by(SavedCollection.is_default.desc(), SavedCollection.created_at.asc())
    )
    if customer_id:
        stmt = stmt.where(SavedCollection.customer_id == customer_id)
    else:
        stmt = stmt.where(SavedCollection.guest_token == guest_token)
    res = await db.execute(stmt)
    return list(res.scalars().unique().all())


async def _get_or_create_default_collection(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> SavedCollection:
    if customer_id:
        stmt = select(SavedCollection).where(
            SavedCollection.customer_id == customer_id,
            SavedCollection.is_default.is_(True),
        )
    elif guest_token:
        stmt = select(SavedCollection).where(
            SavedCollection.guest_token == guest_token,
            SavedCollection.is_default.is_(True),
        )
    else:
        raise WishlistValidationError("Missing wishlist owner.")

    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing is not None:
        return existing

    collection = SavedCollection(
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
        name=DEFAULT_WISHLIST_NAME,
        is_default=True,
    )
    db.add(collection)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            return existing
        raise
    return collection


async def _get_owned_collection(
    db: AsyncSession,
    collection_id: str,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> SavedCollection:
    if not customer_id and not guest_token:
        raise WishlistNotFoundError("Collection not found.")
    stmt = select(SavedCollection).where(SavedCollection.id == collection_id)
    if customer_id:
        stmt = stmt.where(SavedCollection.customer_id == customer_id)
    else:
        stmt = stmt.where(SavedCollection.guest_token == guest_token)
    collection = (await db.execute(stmt)).scalar_one_or_none()
    if collection is None:
        raise WishlistNotFoundError("Collection not found.")
    return collection


async def _get_valid_product(db: AsyncSession, product_id: str) -> Product:
    stmt = select(Product).where(
        Product.id == product_id,
        Product.is_active.is_(True),
        Product.approval_status.in_(("APPROVED", "COMING_SOON")),
    )
    product = (await db.execute(stmt)).scalar_one_or_none()
    if product is None:
        raise WishlistNotFoundError("Product not found.")
    return product


def _serialize_item(item: SavedCollectionItem) -> WishlistProductOut | None:
    product = item.product
    if (
        product is None
        or not product.is_active
        or product.approval_status not in ("APPROVED", "COMING_SOON")
    ):
        return None

    sorted_images = sorted(
        product.images or [],
        key=lambda img: (not img.is_primary, img.display_order),
    )
    primary_img: ProductImage | None = sorted_images[0] if sorted_images else None
    in_stock = any(v.is_active and v.stock_quantity > 0 for v in (product.variants or []))
    cat: Category | None = product.category
    dept: Department | None = product.department

    return WishlistProductOut(
        product_id=product.id,
        slug=product.slug,
        name=product.name,
        subtitle=product.subtitle,
        price_paise=product.price_paise,
        currency=product.currency,
        category_slug=cat.slug if cat else "",
        category_name=cat.name if cat else "",
        department_slug=dept.slug if dept else None,
        is_new_arrival=product.is_new_arrival,
        is_coming_soon=(product.approval_status == "COMING_SOON"),
        in_stock=in_stock,
        primary_image_path=primary_img.image_path if primary_img else None,
        primary_image_alt=primary_img.alt_text if primary_img else product.name,
        added_at=item.created_at,
    )


def _serialize_state(
    collections: list[SavedCollection],
    *,
    is_authenticated: bool,
) -> WishlistStateOut:
    serialized_collections: list[SavedCollectionOut] = []
    distinct_ids: list[str] = []
    seen_ids: set[str] = set()
    default_count = 0

    for col in collections:
        out_items: list[WishlistProductOut] = []
        for raw_item in col.items:
            ser = _serialize_item(raw_item)
            if ser is not None:
                out_items.append(ser)
                if ser.product_id not in seen_ids:
                    seen_ids.add(ser.product_id)
                    distinct_ids.append(ser.product_id)
        if col.is_default:
            default_count = len(out_items)
        serialized_collections.append(
            SavedCollectionOut(
                id=col.id,
                name=col.name,
                is_default=col.is_default,
                item_count=len(out_items),
                created_at=col.created_at,
                updated_at=col.updated_at,
                items=out_items,
            )
        )

    return WishlistStateOut(
        is_authenticated=is_authenticated,
        default_count=default_count,
        distinct_product_count=len(distinct_ids),
        collection_count=len(serialized_collections),
        saved_product_ids=distinct_ids,
        collections=serialized_collections,
    )


async def get_wishlist_state(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> WishlistStateOut:
    """Return full wishlist and saved collections state for customer or guest."""
    if customer_id:
        await _get_or_create_default_collection(
            db, customer_id=customer_id, guest_token=None
        )
        await db.commit()
    collections = await _load_collections(
        db,
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
    )
    return _serialize_state(collections, is_authenticated=bool(customer_id))


async def get_wishlist_count(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
) -> WishlistCountOut:
    """Return lightweight wishlist counts for header navigation."""
    if not customer_id and not guest_token:
        return WishlistCountOut(
            default_count=0,
            distinct_product_count=0,
            collection_count=0,
        )

    owner_filter = (
        SavedCollection.customer_id == customer_id
        if customer_id
        else SavedCollection.guest_token == guest_token
    )
    col_count = (
        await db.execute(
            select(func.count(SavedCollection.id)).where(owner_filter)
        )
    ).scalar_one()

    distinct_count = (
        await db.execute(
            select(func.count(func.distinct(SavedCollectionItem.product_id)))
            .select_from(SavedCollectionItem)
            .join(
                SavedCollection,
                SavedCollectionItem.collection_id == SavedCollection.id,
            )
            .join(Product, SavedCollectionItem.product_id == Product.id)
            .where(
                owner_filter,
                Product.is_active.is_(True),
                Product.approval_status.in_(("APPROVED", "COMING_SOON")),
            )
        )
    ).scalar_one()

    default_count = (
        await db.execute(
            select(func.count(SavedCollectionItem.id))
            .select_from(SavedCollectionItem)
            .join(
                SavedCollection,
                SavedCollectionItem.collection_id == SavedCollection.id,
            )
            .join(Product, SavedCollectionItem.product_id == Product.id)
            .where(
                owner_filter,
                SavedCollection.is_default.is_(True),
                Product.is_active.is_(True),
                Product.approval_status.in_(("APPROVED", "COMING_SOON")),
            )
        )
    ).scalar_one()

    return WishlistCountOut(
        default_count=int(default_count or 0),
        distinct_product_count=int(distinct_count or 0),
        collection_count=int(col_count or 0),
    )


async def add_item_to_collection(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
    product_id: str,
    collection_id: str | None = None,
) -> tuple[WishlistStateOut, str | None]:
    """Idempotently add an approved product to the target or default collection."""
    effective_guest = None if customer_id else (guest_token or generate_guest_token())
    await _get_valid_product(db, product_id)

    if collection_id:
        collection = await _get_owned_collection(
            db,
            collection_id,
            customer_id=customer_id,
            guest_token=effective_guest,
        )
    else:
        collection = await _get_or_create_default_collection(
            db, customer_id=customer_id, guest_token=effective_guest
        )

    existing = (
        await db.execute(
            select(SavedCollectionItem).where(
                SavedCollectionItem.collection_id == collection.id,
                SavedCollectionItem.product_id == product_id,
            )
        )
    ).scalar_one_or_none()
    if existing is None:
        db.add(
            SavedCollectionItem(
                collection_id=collection.id,
                product_id=product_id,
            )
        )
        try:
            await db.flush()
        except IntegrityError:
            await db.rollback()
    await db.commit()

    collections = await _load_collections(
        db, customer_id=customer_id, guest_token=effective_guest
    )
    return (
        _serialize_state(collections, is_authenticated=bool(customer_id)),
        effective_guest,
    )


async def remove_item_from_collection(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
    product_id: str,
    collection_id: str | None = None,
) -> WishlistStateOut:
    """Idempotently remove a product from the target collection or all collections if omitted."""
    if not customer_id and not guest_token:
        return WishlistStateOut(
            is_authenticated=False,
            default_count=0,
            distinct_product_count=0,
            collection_count=0,
            saved_product_ids=[],
            collections=[],
        )

    if collection_id:
        collection = await _get_owned_collection(
            db,
            collection_id,
            customer_id=customer_id,
            guest_token=None if customer_id else guest_token,
        )
        items = (
            await db.execute(
                select(SavedCollectionItem).where(
                    SavedCollectionItem.collection_id == collection.id,
                    SavedCollectionItem.product_id == product_id,
                )
            )
        ).scalars().all()
        for item in items:
            await db.delete(item)
    else:
        # Remove from default Wishlist (or all collections? Removing from default wishlist
        # when toggling default heart; if user removes from /wishlist default tab, remove from default).
        default_col = await _get_or_create_default_collection(
            db,
            customer_id=customer_id,
            guest_token=None if customer_id else guest_token,
        )
        items = (
            await db.execute(
                select(SavedCollectionItem).where(
                    SavedCollectionItem.collection_id == default_col.id,
                    SavedCollectionItem.product_id == product_id,
                )
            )
        ).scalars().all()
        for item in items:
            await db.delete(item)

    await db.commit()
    collections = await _load_collections(
        db,
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
    )
    return _serialize_state(collections, is_authenticated=bool(customer_id))


async def create_collection(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
    name: str,
) -> tuple[SavedCollectionOut, str | None]:
    """Create a named collection for a customer or guest."""
    cleaned = name.strip()
    if not cleaned:
        raise WishlistValidationError("Collection name cannot be empty.")
    if cleaned.lower() == DEFAULT_WISHLIST_NAME.lower():
        raise WishlistConflictError("A default Wishlist collection already exists.")

    effective_guest = None if customer_id else (guest_token or generate_guest_token())
    await _get_or_create_default_collection(
        db, customer_id=customer_id, guest_token=effective_guest
    )

    dup_stmt = select(SavedCollection).where(
        func.lower(SavedCollection.name) == cleaned.lower()
    )
    if customer_id:
        dup_stmt = dup_stmt.where(SavedCollection.customer_id == customer_id)
    else:
        dup_stmt = dup_stmt.where(SavedCollection.guest_token == effective_guest)
    if (await db.execute(dup_stmt)).scalar_one_or_none() is not None:
        raise WishlistConflictError(f'A collection named "{cleaned}" already exists.')

    col = SavedCollection(
        customer_id=customer_id,
        guest_token=None if customer_id else effective_guest,
        name=cleaned,
        is_default=False,
    )
    db.add(col)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise WishlistConflictError(f'A collection named "{cleaned}" already exists.')
    await db.refresh(col)

    return (
        SavedCollectionOut(
            id=col.id,
            name=col.name,
            is_default=col.is_default,
            item_count=0,
            created_at=col.created_at,
            updated_at=col.updated_at,
            items=[],
        ),
        effective_guest,
    )


async def rename_collection(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
    collection_id: str,
    name: str,
) -> SavedCollectionOut:
    """Rename an owned non-default collection."""
    cleaned = name.strip()
    if not cleaned:
        raise WishlistValidationError("Collection name cannot be empty.")

    col = await _get_owned_collection(
        db,
        collection_id,
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
    )
    if col.is_default:
        raise WishlistValidationError("The default Wishlist collection cannot be renamed.")
    if cleaned.lower() == DEFAULT_WISHLIST_NAME.lower():
        raise WishlistConflictError("A default Wishlist collection already exists.")

    dup_stmt = select(SavedCollection).where(
        SavedCollection.id != col.id,
        func.lower(SavedCollection.name) == cleaned.lower(),
    )
    if customer_id:
        dup_stmt = dup_stmt.where(SavedCollection.customer_id == customer_id)
    else:
        dup_stmt = dup_stmt.where(SavedCollection.guest_token == guest_token)
    if (await db.execute(dup_stmt)).scalar_one_or_none() is not None:
        raise WishlistConflictError(f'A collection named "{cleaned}" already exists.')

    col.name = cleaned
    await db.commit()

    collections = await _load_collections(
        db,
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
    )
    for ser in _serialize_state(
        collections, is_authenticated=bool(customer_id)
    ).collections:
        if ser.id == col.id:
            return ser
    raise WishlistNotFoundError("Collection not found.")


async def delete_collection(
    db: AsyncSession,
    *,
    customer_id: str | None,
    guest_token: str | None,
    collection_id: str,
) -> WishlistStateOut:
    """Delete an owned non-default collection."""
    col = await _get_owned_collection(
        db,
        collection_id,
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
    )
    if col.is_default:
        raise WishlistValidationError("The default Wishlist collection cannot be deleted.")

    await db.delete(col)
    await db.commit()

    collections = await _load_collections(
        db,
        customer_id=customer_id,
        guest_token=None if customer_id else guest_token,
    )
    return _serialize_state(collections, is_authenticated=bool(customer_id))


async def merge_guest_wishlist_into_customer(
    db: AsyncSession,
    *,
    customer_id: str,
    guest_token: str | None,
    commit: bool = True,
) -> tuple[int, int]:
    """Transactionally merge guest wishlist and collections into customer account."""
    valid_token = validate_guest_token(guest_token)
    if not valid_token:
        return (0, 0)

    guest_cols = (
        await db.execute(
            select(SavedCollection)
            .options(selectinload(SavedCollection.items))
            .where(SavedCollection.guest_token == valid_token)
        )
    ).scalars().unique().all()

    if not guest_cols:
        return (0, 0)

    customer_default = await _get_or_create_default_collection(
        db, customer_id=customer_id, guest_token=None
    )
    existing_customer_cols = (
        await db.execute(
            select(SavedCollection)
            .options(selectinload(SavedCollection.items))
            .where(SavedCollection.customer_id == customer_id)
        )
    ).scalars().unique().all()

    cols_by_lower_name = {c.name.lower(): c for c in existing_customer_cols}
    merged_items = 0
    merged_collections = 0

    for g_col in guest_cols:
        if g_col.is_default:
            target_col = customer_default
        else:
            target_col = cols_by_lower_name.get(g_col.name.lower())
            if target_col is None:
                target_col = SavedCollection(
                    customer_id=customer_id,
                    guest_token=None,
                    name=g_col.name,
                    is_default=False,
                )
                db.add(target_col)
                await db.flush()
                cols_by_lower_name[g_col.name.lower()] = target_col
                merged_collections += 1

        existing_product_ids = {
            it.product_id
            for it in (
                await db.execute(
                    select(SavedCollectionItem).where(
                        SavedCollectionItem.collection_id == target_col.id
                    )
                )
            ).scalars().all()
        }

        for g_item in g_col.items:
            if g_item.product_id not in existing_product_ids:
                db.add(
                    SavedCollectionItem(
                        collection_id=target_col.id,
                        product_id=g_item.product_id,
                    )
                )
                existing_product_ids.add(g_item.product_id)
                merged_items += 1

        await db.delete(g_col)

    if commit:
        await db.commit()
    else:
        await db.flush()
    return (merged_items, merged_collections)
