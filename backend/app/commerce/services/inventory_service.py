"""Inventory receiving, ledger recording, and administrative overview services."""

import uuid
from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Customer,
    Department,
    InventoryMovement,
    Product,
    ProductVariant,
)
from app.commerce.schemas.inventory import (
    InventoryMovementOut,
    InventoryOverviewOut,
    InventoryReceiveIn,
    InventoryReceiveOut,
    InventoryVariantRowOut,
)
from app.commerce.services.catalog_service import (
    PUBLIC_VISIBLE_STATUSES,
    _is_valid_public_image_path,
)


class InventoryError(Exception):
    """Base error for inventory operations."""


class InventoryNotFoundError(InventoryError):
    """Raised when a target variant or product does not exist."""


class InventoryValidationError(InventoryError):
    """Raised when inventory payload validation fails."""


class InventoryConflictError(InventoryError):
    """Raised when an idempotency key is reused with conflicting parameters."""


def _compute_commercial_flags(product: Product, *, variant_in_stock: bool) -> tuple[str, bool]:
    """Compute product commercial availability without mutating product state."""
    any_in_stock = variant_in_stock or any(
        v.is_active and v.stock_quantity > 0 for v in product.variants
    )
    is_purchasable = bool(
        product.is_active and product.approval_status == "APPROVED" and any_in_stock
    )
    if not product.is_active or product.approval_status not in PUBLIC_VISIBLE_STATUSES:
        availability_state = "INACTIVE"
    elif is_purchasable:
        availability_state = "AVAILABLE"
    else:
        availability_state = "UNAVAILABLE"
    return availability_state, is_purchasable


async def receive_inventory(
    db: AsyncSession,
    *,
    payload: InventoryReceiveIn,
    actor: Customer,
) -> InventoryReceiveOut:
    """Atomically increment variant stock and append an immutable InventoryMovement."""
    reason = payload.reason.strip()
    if len(reason) < 3:
        raise InventoryValidationError("Reason must be at least 3 non-whitespace characters.")
    if payload.quantity <= 0:
        raise InventoryValidationError("Received quantity must be greater than zero.")

    idem_key = payload.idempotency_key.strip() if payload.idempotency_key else None
    if idem_key == "":
        idem_key = None

    if idem_key is not None:
        existing = await db.scalar(
            select(InventoryMovement).where(InventoryMovement.idempotency_key == idem_key)
        )
        if existing is not None:
            if (
                existing.variant_id != payload.variant_id
                or existing.quantity_change != payload.quantity
            ):
                raise InventoryConflictError(
                    "Idempotency key was already used for a different variant or quantity."
                )
            variant = await db.scalar(
                select(ProductVariant)
                .where(ProductVariant.id == existing.variant_id)
                .options(selectinload(ProductVariant.product).selectinload(Product.variants))
            )
            if variant is None or variant.product is None:
                raise InventoryNotFoundError("Target variant no longer exists.")
            availability_state, is_purchasable = _compute_commercial_flags(
                variant.product, variant_in_stock=variant.stock_quantity > 0
            )
            return InventoryReceiveOut(
                idempotent_replay=True,
                variant_id=variant.id,
                product_id=variant.product_id,
                sku=variant.sku,
                previous_stock_quantity=existing.previous_stock_quantity,
                resulting_stock_quantity=existing.resulting_stock_quantity,
                approval_status=variant.product.approval_status,
                availability_state=availability_state,
                is_purchasable=is_purchasable,
                movement=InventoryMovementOut.model_validate(existing),
            )

    variant = await db.scalar(
        select(ProductVariant)
        .where(ProductVariant.id == payload.variant_id)
        .options(selectinload(ProductVariant.product).selectinload(Product.variants))
    )
    if variant is None or variant.product is None:
        raise InventoryNotFoundError(f"Variant '{payload.variant_id}' not found.")
    if not variant.is_active:
        raise InventoryValidationError("Cannot receive stock for an inactive variant.")

    product = variant.product

    try:
        resulting_stock = await db.scalar(
            update(ProductVariant)
            .where(ProductVariant.id == variant.id)
            .values(stock_quantity=ProductVariant.stock_quantity + payload.quantity)
            .returning(ProductVariant.stock_quantity)
        )
        if resulting_stock is None:
            raise InventoryNotFoundError(f"Variant '{payload.variant_id}' not found.")

        resulting_stock_int = int(resulting_stock)
        previous_stock_int = resulting_stock_int - payload.quantity

        movement = InventoryMovement(
            id=str(uuid.uuid4()),
            product_id=product.id,
            variant_id=variant.id,
            sku=variant.sku,
            movement_type="RECEIPT",
            quantity_change=payload.quantity,
            previous_stock_quantity=previous_stock_int,
            resulting_stock_quantity=resulting_stock_int,
            reason=reason,
            actor_id=actor.id,
            idempotency_key=idem_key,
        )
        db.add(movement)
        await db.flush()
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        if idem_key is not None:
            existing = await db.scalar(
                select(InventoryMovement).where(InventoryMovement.idempotency_key == idem_key)
            )
            if existing is not None:
                if (
                    existing.variant_id != payload.variant_id
                    or existing.quantity_change != payload.quantity
                ):
                    raise InventoryConflictError(
                        "Idempotency key was already used for a different variant or quantity."
                    ) from exc
                availability_state, is_purchasable = _compute_commercial_flags(
                    product, variant_in_stock=resulting_stock_int > 0 if "resulting_stock_int" in locals() else False
                )
                return InventoryReceiveOut(
                    idempotent_replay=True,
                    variant_id=existing.variant_id,
                    product_id=existing.product_id,
                    sku=existing.sku,
                    previous_stock_quantity=existing.previous_stock_quantity,
                    resulting_stock_quantity=existing.resulting_stock_quantity,
                    approval_status=product.approval_status,
                    availability_state=availability_state,
                    is_purchasable=is_purchasable,
                    movement=InventoryMovementOut.model_validate(existing),
                )
        raise InventoryError("Failed to record inventory receipt.") from exc
    except Exception:
        await db.rollback()
        raise

    await db.refresh(variant)
    await db.refresh(product)
    availability_state, is_purchasable = _compute_commercial_flags(
        product, variant_in_stock=variant.stock_quantity > 0
    )
    return InventoryReceiveOut(
        idempotent_replay=False,
        variant_id=variant.id,
        product_id=product.id,
        sku=variant.sku,
        previous_stock_quantity=previous_stock_int,
        resulting_stock_quantity=resulting_stock_int,
        approval_status=product.approval_status,
        availability_state=availability_state,
        is_purchasable=is_purchasable,
        movement=InventoryMovementOut.model_validate(movement),
    )


async def list_inventory_movements(
    db: AsyncSession,
    *,
    variant_id: str | None = None,
    limit: int = 50,
) -> list[InventoryMovementOut]:
    """Return recent immutable inventory movement records."""
    stmt = select(InventoryMovement).order_by(InventoryMovement.created_at.desc()).limit(limit)
    if variant_id:
        stmt = stmt.where(InventoryMovement.variant_id == variant_id)
    rows = (await db.scalars(stmt)).all()
    return [InventoryMovementOut.model_validate(r) for r in rows]


async def list_inventory_overview(
    db: AsyncSession,
    *,
    q: str | None = None,
    department: str | None = None,
    stock_filter: str | None = None,
    limit: int = 200,
) -> InventoryOverviewOut:
    """Return searchable product variants and recent stock movement history."""
    stmt = (
        select(ProductVariant)
        .join(ProductVariant.product)
        .options(
            selectinload(ProductVariant.product).selectinload(Product.department),
            selectinload(ProductVariant.product).selectinload(Product.category),
            selectinload(ProductVariant.product).selectinload(Product.images),
            selectinload(ProductVariant.product).selectinload(Product.variants),
        )
        .order_by(Product.name.asc(), ProductVariant.sku.asc())
    )

    if department:
        stmt = stmt.join(Product.department).where(Department.slug == department)

    if stock_filter == "zero":
        stmt = stmt.where(ProductVariant.stock_quantity == 0)
    elif stock_filter == "in_stock":
        stmt = stmt.where(ProductVariant.stock_quantity > 0)

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                ProductVariant.sku.ilike(pattern),
                Product.name.ilike(pattern),
                Product.slug.ilike(pattern),
            )
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_variants = int((await db.scalar(count_stmt)) or 0)

    variants = (await db.scalars(stmt.limit(limit))).all()
    variant_rows: list[InventoryVariantRowOut] = []
    for v in variants:
        prod = v.product
        primary_img = next((img for img in prod.images if img.is_primary), None)
        image_ready = bool(
            primary_img is not None and _is_valid_public_image_path(primary_img.image_path)
        )
        availability_state, is_purchasable = _compute_commercial_flags(
            prod, variant_in_stock=v.stock_quantity > 0
        )
        variant_rows.append(
            InventoryVariantRowOut(
                variant_id=v.id,
                product_id=prod.id,
                product_slug=prod.slug,
                product_name=prod.name,
                department_slug=prod.department.slug if prod.department else "clothing",
                department_name=prod.department.name if prod.department else "AUREN Clothing",
                category_name=prod.category.name if prod.category else "",
                sku=v.sku,
                color_name=v.color_name,
                size=v.size,
                stock_quantity=v.stock_quantity,
                approval_status=prod.approval_status,
                image_readiness="READY" if image_ready else "COMING_SOON",
                availability_state=availability_state,
                is_purchasable=is_purchasable,
                is_active=v.is_active,
            )
        )

    movements = await list_inventory_movements(db, limit=50)
    return InventoryOverviewOut(
        variants=variant_rows,
        movements=movements,
        total_variants=total_variants,
    )
