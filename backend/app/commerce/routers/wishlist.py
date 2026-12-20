"""Wishlist and Saved Collections API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import (
    get_current_customer,
    get_optional_customer,
    get_wishlist_session_token,
)
from app.commerce.schemas.wishlist import (
    CollectionCreateIn,
    CollectionUpdateIn,
    SavedCollectionOut,
    WishlistCountOut,
    WishlistItemMutateIn,
    WishlistMergeOut,
    WishlistStateOut,
)
from app.commerce.services.wishlist_service import (
    WishlistConflictError,
    WishlistError,
    WishlistNotFoundError,
    WishlistRateLimitError,
    WishlistValidationError,
    add_item_to_collection,
    check_guest_rate_limit,
    create_collection,
    delete_collection,
    get_wishlist_count,
    get_wishlist_state,
    merge_guest_wishlist_into_customer,
    remove_item_from_collection,
    rename_collection,
    validate_guest_token,
)

router = APIRouter(prefix="/wishlist", tags=["wishlist"])


def _handle_wishlist_error(exc: WishlistError) -> HTTPException:
    if isinstance(exc, WishlistRateLimitError):
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)
        )
    if isinstance(exc, WishlistNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, WishlistConflictError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, WishlistValidationError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _enforce_guest_rate_limit(
    request: Request, customer: Customer | None, guest_token: str | None
) -> None:
    if customer is not None:
        return
    client_ip = request.client.host if request.client else "unknown"
    key = f"wishlist_guest:{guest_token or client_ip}"
    check_guest_rate_limit(key, max_requests=60, window_seconds=60)


def _attach_guest_header(response: Response, guest_token: str | None) -> None:
    if guest_token:
        response.headers["X-Wishlist-Session"] = guest_token


@router.get("", response_model=WishlistStateOut)
async def get_wishlist(
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_wishlist_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> WishlistStateOut:
    """Return full wishlist and saved collections for customer or guest."""
    guest_token = None if customer else validate_guest_token(raw_guest_token)
    return await get_wishlist_state(
        db,
        customer_id=customer.id if customer else None,
        guest_token=guest_token,
    )


@router.get("/count", response_model=WishlistCountOut)
async def get_wishlist_counts(
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_wishlist_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> WishlistCountOut:
    """Return lightweight wishlist counts for navigation badge."""
    guest_token = None if customer else validate_guest_token(raw_guest_token)
    return await get_wishlist_count(
        db,
        customer_id=customer.id if customer else None,
        guest_token=guest_token,
    )


@router.post("/items", response_model=WishlistStateOut)
async def add_to_wishlist(
    payload: WishlistItemMutateIn,
    request: Request,
    response: Response,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_wishlist_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> WishlistStateOut:
    """Idempotently add a product to the default Wishlist."""
    guest_token = None if customer else validate_guest_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        state, issued_guest = await add_item_to_collection(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            product_id=payload.product_id,
        )
        _attach_guest_header(response, issued_guest)
        return state
    except WishlistError as exc:
        raise _handle_wishlist_error(exc)


@router.delete("/items/{product_id}", response_model=WishlistStateOut)
async def remove_from_wishlist(
    product_id: str,
    request: Request,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_wishlist_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> WishlistStateOut:
    """Idempotently remove a product from the default Wishlist."""
    guest_token = None if customer else validate_guest_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        return await remove_item_from_collection(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            product_id=product_id,
        )
    except WishlistError as exc:
        raise _handle_wishlist_error(exc)


@router.post(
    "/collections",
    response_model=SavedCollectionOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_saved_collection(
    payload: CollectionCreateIn,
    request: Request,
    response: Response,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_wishlist_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> SavedCollectionOut:
    """Create a named Saved Collection."""
    guest_token = None if customer else validate_guest_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        col, issued_guest = await create_collection(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            name=payload.name,
        )
        _attach_guest_header(response, issued_guest)
        return col
    except WishlistError as exc:
        raise _handle_wishlist_error(exc)


@router.patch("/collections/{collection_id}", response_model=SavedCollectionOut)
async def update_saved_collection(
    collection_id: str,
    payload: CollectionUpdateIn,
    request: Request,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_wishlist_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> SavedCollectionOut:
    """Rename an owned non-default Saved Collection."""
    guest_token = None if customer else validate_guest_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        return await rename_collection(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            collection_id=collection_id,
            name=payload.name,
        )
    except WishlistError as exc:
        raise _handle_wishlist_error(exc)


@router.delete("/collections/{collection_id}", response_model=WishlistStateOut)
async def delete_saved_collection(
    collection_id: str,
    request: Request,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_wishlist_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> WishlistStateOut:
    """Delete an owned non-default Saved Collection."""
    guest_token = None if customer else validate_guest_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        return await delete_collection(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            collection_id=collection_id,
        )
    except WishlistError as exc:
        raise _handle_wishlist_error(exc)


@router.post("/collections/{collection_id}/items", response_model=WishlistStateOut)
async def add_to_saved_collection(
    collection_id: str,
    payload: WishlistItemMutateIn,
    request: Request,
    response: Response,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_wishlist_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> WishlistStateOut:
    """Idempotently add a product to a specific owned collection."""
    guest_token = None if customer else validate_guest_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        state, issued_guest = await add_item_to_collection(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            product_id=payload.product_id,
            collection_id=collection_id,
        )
        _attach_guest_header(response, issued_guest)
        return state
    except WishlistError as exc:
        raise _handle_wishlist_error(exc)


@router.delete(
    "/collections/{collection_id}/items/{product_id}",
    response_model=WishlistStateOut,
)
async def remove_from_saved_collection(
    collection_id: str,
    product_id: str,
    request: Request,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_wishlist_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> WishlistStateOut:
    """Idempotently remove a product from a specific owned collection."""
    guest_token = None if customer else validate_guest_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        return await remove_item_from_collection(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            product_id=product_id,
            collection_id=collection_id,
        )
    except WishlistError as exc:
        raise _handle_wishlist_error(exc)


@router.post("/merge", response_model=WishlistMergeOut)
async def merge_guest_wishlist(
    customer: Customer = Depends(get_current_customer),
    raw_guest_token: str | None = Depends(get_wishlist_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> WishlistMergeOut:
    """Explicitly merge guest wishlist and collections into the authenticated customer."""
    merged_items, merged_collections = await merge_guest_wishlist_into_customer(
        db,
        customer_id=customer.id,
        guest_token=raw_guest_token,
    )
    state = await get_wishlist_state(
        db,
        customer_id=customer.id,
        guest_token=None,
    )
    return WishlistMergeOut(
        merged_items=merged_items,
        merged_collections=merged_collections,
        state=state,
    )
