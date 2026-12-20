"""Shopping cart endpoints with guest session isolation."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Cart
from app.commerce.routers.deps import get_active_cart
from app.commerce.schemas import CartItemAddIn, CartItemUpdateIn, CartOut
from app.commerce.services.cart_service import (
    CartNotFoundError,
    CartValidationError,
    add_cart_item,
    remove_cart_item,
    serialize_cart,
    update_cart_item,
)

router = APIRouter(prefix="/cart", tags=["cart"])


def _attach_session_header(response: Response, cart_out: CartOut) -> CartOut:
    response.headers["X-Cart-Session"] = cart_out.session_token
    return cart_out


@router.get("", response_model=CartOut)
async def get_cart(
    response: Response,
    cart: Cart = Depends(get_active_cart),
    db: AsyncSession = Depends(get_commerce_db),
) -> CartOut:
    """Get the active shopping bag for the current session or customer."""
    cart_out = await serialize_cart(db, cart)
    return _attach_session_header(response, cart_out)


@router.post("/items", response_model=CartOut, status_code=status.HTTP_200_OK)
async def add_item_to_cart(
    payload: CartItemAddIn,
    response: Response,
    cart: Cart = Depends(get_active_cart),
    db: AsyncSession = Depends(get_commerce_db),
) -> CartOut:
    """Add a product variant to the active shopping bag."""
    try:
        cart_out = await add_cart_item(
            db,
            cart,
            variant_id=payload.variant_id,
            configuration_id=payload.configuration_id,
            quantity=payload.quantity,
        )
        return _attach_session_header(response, cart_out)
    except CartValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.patch("/items/{item_id}", response_model=CartOut)
async def update_item_in_cart(
    item_id: str,
    payload: CartItemUpdateIn,
    response: Response,
    cart: Cart = Depends(get_active_cart),
    db: AsyncSession = Depends(get_commerce_db),
) -> CartOut:
    """Update item quantity or remove it when quantity is 0."""
    try:
        cart_out = await update_cart_item(
            db,
            cart,
            item_id=item_id,
            quantity=payload.quantity,
        )
        return _attach_session_header(response, cart_out)
    except CartNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except CartValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.delete("/items/{item_id}", response_model=CartOut)
async def delete_item_from_cart(
    item_id: str,
    response: Response,
    cart: Cart = Depends(get_active_cart),
    db: AsyncSession = Depends(get_commerce_db),
) -> CartOut:
    """Remove a line item from the active shopping bag."""
    try:
        cart_out = await remove_cart_item(db, cart, item_id=item_id)
        return _attach_session_header(response, cart_out)
    except CartNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
