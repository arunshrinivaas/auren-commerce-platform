"""Administrative inventory receiving and movement history endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import require_roles
from app.commerce.schemas.inventory import (
    InventoryMovementOut,
    InventoryOverviewOut,
    InventoryReceiveIn,
    InventoryReceiveOut,
)
from app.commerce.services.inventory_service import (
    InventoryConflictError,
    InventoryError,
    InventoryNotFoundError,
    InventoryValidationError,
    list_inventory_movements,
    list_inventory_overview,
    receive_inventory,
)

router = APIRouter(tags=["inventory"])


@router.get("/admin/inventory", response_model=InventoryOverviewOut)
async def admin_inventory_overview(
    q: str | None = Query(default=None),
    department: str | None = Query(default=None),
    stock_filter: str | None = Query(default=None, pattern="^(zero|in_stock)$"),
    limit: int = Query(default=200, ge=1, le=600),
    _staff: Customer = Depends(require_roles("CURATOR", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> InventoryOverviewOut:
    """List searchable product variants and recent immutable stock movements."""
    return await list_inventory_overview(
        db,
        q=q,
        department=department,
        stock_filter=stock_filter,
        limit=limit,
    )


@router.get("/admin/inventory/movements", response_model=list[InventoryMovementOut])
async def admin_inventory_movements(
    variant_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    _staff: Customer = Depends(require_roles("CURATOR", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[InventoryMovementOut]:
    """List recent immutable stock movement ledger entries."""
    return await list_inventory_movements(db, variant_id=variant_id, limit=limit)


@router.post("/admin/inventory/receive", response_model=InventoryReceiveOut)
async def admin_receive_inventory(
    payload: InventoryReceiveIn,
    staff: Customer = Depends(require_roles("CURATOR", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> InventoryReceiveOut:
    """Receive positive stock for an existing variant and record an immutable ledger entry."""
    try:
        return await receive_inventory(db, payload=payload, actor=staff)
    except InventoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InventoryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except InventoryValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except InventoryError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
