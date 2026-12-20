"""Checkout and order retrieval endpoints."""

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Cart, Customer
from app.commerce.routers.deps import get_active_cart, get_optional_customer
from app.commerce.schemas import CheckoutIn, OrderOut
from app.commerce.schemas.order import OrderFulfilmentUpdateIn
from app.commerce.services.order_service import (
    CheckoutConflictError,
    CheckoutEntitlementError,
    CheckoutError,
    InsufficientStockError,
    OrderNotFoundError,
    get_order_by_number,
    place_order,
    update_order_fulfilment,
)

router = APIRouter(tags=["orders"])


@router.post("/checkout", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def checkout(
    payload: CheckoutIn,
    request: Request,
    cart: Cart = Depends(get_active_cart),
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> OrderOut:
    """Complete transactional checkout with simulated payment confirmation."""
    try:
        return await place_order(
            db,
            cart=cart,
            payload=payload,
            customer_id=customer.id if customer else None,
            correlation_id=getattr(request.state, "correlation_id", None),
        )
    except CheckoutEntitlementError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except (InsufficientStockError, CheckoutConflictError) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except CheckoutError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/orders/{order_number}", response_model=OrderOut)
async def get_order(
    order_number: str,
    x_order_receipt_token: str | None = Header(default=None, alias="X-Order-Receipt-Token"),
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> OrderOut:
    """Retrieve order confirmation details with strict ownership or header receipt token."""
    try:
        return await get_order_by_number(
            db,
            order_number,
            customer_id=customer.id if customer else None,
            receipt_token=x_order_receipt_token,
        )
    except OrderNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/orders/{order_number}/fulfilment", response_model=OrderOut)
async def transition_order_fulfilment(
    order_number: str,
    payload: OrderFulfilmentUpdateIn,
    request: Request,
    x_order_receipt_token: str | None = Header(default=None, alias="X-Order-Receipt-Token"),
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> OrderOut:
    """Progress order or order-item fulfilment lifecycle and sync wardrobe ownership."""
    try:
        return await update_order_fulfilment(
            db,
            order_number,
            payload=payload,
            customer_id=customer.id if customer else None,
            receipt_token=x_order_receipt_token,
            correlation_id=getattr(request.state, "correlation_id", None),
        )
    except OrderNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except CheckoutError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
