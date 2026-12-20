"""Recently Viewed Products and Product Comparison API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import (
    get_current_customer,
    get_discovery_session_token,
    get_optional_customer,
)
from app.commerce.schemas.discovery import (
    ComparisonMutateIn,
    ComparisonStateOut,
    DiscoveryMergeOut,
    RecentlyViewedRecordIn,
    RecentlyViewedStateOut,
)
from app.commerce.services.discovery_service import (
    DiscoveryError,
    DiscoveryLimitError,
    DiscoveryNotFoundError,
    DiscoveryRateLimitError,
    add_to_comparison,
    check_discovery_guest_rate_limit,
    clear_comparison,
    clear_recently_viewed,
    get_comparison_state,
    get_recently_viewed,
    merge_guest_discovery_into_customer,
    record_recently_viewed,
    remove_from_comparison,
    remove_recently_viewed_item,
    validate_discovery_token,
)

router = APIRouter(prefix="/discovery", tags=["discovery"])


def _handle_discovery_error(exc: DiscoveryError) -> HTTPException:
    if isinstance(exc, DiscoveryRateLimitError):
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)
        )
    if isinstance(exc, DiscoveryNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, DiscoveryLimitError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _enforce_guest_rate_limit(
    request: Request, customer: Customer | None, guest_token: str | None
) -> None:
    if customer is not None:
        return
    client_ip = request.client.host if request.client else "unknown"
    key = f"discovery_guest:{guest_token or client_ip}"
    check_discovery_guest_rate_limit(key, max_requests=60, window_seconds=60)


def _attach_guest_header(response: Response, guest_token: str | None) -> None:
    if guest_token:
        response.headers["X-Discovery-Session"] = guest_token


@router.get("/recently-viewed", response_model=RecentlyViewedStateOut)
async def list_recently_viewed(
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> RecentlyViewedStateOut:
    guest_token = None if customer else validate_discovery_token(raw_guest_token)
    return await get_recently_viewed(
        db,
        customer_id=customer.id if customer else None,
        guest_token=guest_token,
    )


@router.post("/recently-viewed", response_model=RecentlyViewedStateOut)
async def track_recently_viewed(
    payload: RecentlyViewedRecordIn,
    request: Request,
    response: Response,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> RecentlyViewedStateOut:
    guest_token = None if customer else validate_discovery_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        state, issued_guest = await record_recently_viewed(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            product_id=payload.product_id,
        )
        _attach_guest_header(response, issued_guest)
        return state
    except DiscoveryError as exc:
        raise _handle_discovery_error(exc)


@router.delete("/recently-viewed/{product_id}", response_model=RecentlyViewedStateOut)
async def delete_recently_viewed_item(
    product_id: str,
    request: Request,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> RecentlyViewedStateOut:
    guest_token = None if customer else validate_discovery_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        return await remove_recently_viewed_item(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            product_id=product_id,
        )
    except DiscoveryError as exc:
        raise _handle_discovery_error(exc)


@router.delete("/recently-viewed", response_model=RecentlyViewedStateOut)
async def clear_all_recently_viewed(
    request: Request,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> RecentlyViewedStateOut:
    guest_token = None if customer else validate_discovery_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        return await clear_recently_viewed(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
        )
    except DiscoveryError as exc:
        raise _handle_discovery_error(exc)


@router.get("/comparison", response_model=ComparisonStateOut)
async def get_comparison(
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> ComparisonStateOut:
    guest_token = None if customer else validate_discovery_token(raw_guest_token)
    return await get_comparison_state(
        db,
        customer_id=customer.id if customer else None,
        guest_token=guest_token,
    )


@router.post("/comparison/items", response_model=ComparisonStateOut)
async def add_comparison_item(
    payload: ComparisonMutateIn,
    request: Request,
    response: Response,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> ComparisonStateOut:
    guest_token = None if customer else validate_discovery_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        state, issued_guest = await add_to_comparison(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            product_id=payload.product_id,
        )
        _attach_guest_header(response, issued_guest)
        return state
    except DiscoveryError as exc:
        raise _handle_discovery_error(exc)


@router.delete("/comparison/items/{product_id}", response_model=ComparisonStateOut)
async def delete_comparison_item(
    product_id: str,
    request: Request,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> ComparisonStateOut:
    guest_token = None if customer else validate_discovery_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        return await remove_from_comparison(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
            product_id=product_id,
        )
    except DiscoveryError as exc:
        raise _handle_discovery_error(exc)


@router.delete("/comparison", response_model=ComparisonStateOut)
async def clear_all_comparison(
    request: Request,
    customer: Customer | None = Depends(get_optional_customer),
    raw_guest_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> ComparisonStateOut:
    guest_token = None if customer else validate_discovery_token(raw_guest_token)
    try:
        _enforce_guest_rate_limit(request, customer, guest_token)
        return await clear_comparison(
            db,
            customer_id=customer.id if customer else None,
            guest_token=guest_token,
        )
    except DiscoveryError as exc:
        raise _handle_discovery_error(exc)


@router.post("/merge", response_model=DiscoveryMergeOut)
async def merge_guest_discovery(
    customer: Customer = Depends(get_current_customer),
    raw_guest_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> DiscoveryMergeOut:
    merged_rv, merged_cmp = await merge_guest_discovery_into_customer(
        db,
        customer_id=customer.id,
        guest_token=raw_guest_token,
    )
    return DiscoveryMergeOut(
        merged_recently_viewed=merged_rv,
        merged_comparison=merged_cmp,
    )
