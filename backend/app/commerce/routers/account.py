"""Customer authentication and account management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.core.rate_limit import RateLimitExceededError, check_rate_limit
from app.commerce.routers.deps import (
    get_cart_session_token,
    get_current_customer,
    get_discovery_session_token,
    get_wishlist_session_token,
)
from app.commerce.schemas import (
    AccountUpdateIn,
    AuthResponseOut,
    CustomerOut,
    LoginIn,
    OrderOut,
    RegisterIn,
)
from app.commerce.services.account_service import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    authenticate_customer,
    register_customer,
    update_customer_profile,
)
from app.commerce.services.order_service import list_orders_for_customer

router = APIRouter(tags=["account"])


@router.post(
    "/auth/register",
    response_model=AuthResponseOut,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: RegisterIn,
    request: Request,
    session_token: str | None = Depends(get_cart_session_token),
    wishlist_token: str | None = Depends(get_wishlist_session_token),
    discovery_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> AuthResponseOut:
    """Register a new customer account."""
    client_ip = request.client.host if request.client else "unknown"
    try:
        check_rate_limit(f"auth_register:{client_ip}", max_requests=20, window_seconds=60)
        return await register_customer(
            db,
            payload,
            guest_session_token=session_token,
            guest_wishlist_token=wishlist_token,
            guest_discovery_token=discovery_token,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)
        )
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post("/auth/login", response_model=AuthResponseOut)
async def login(
    payload: LoginIn,
    request: Request,
    session_token: str | None = Depends(get_cart_session_token),
    wishlist_token: str | None = Depends(get_wishlist_session_token),
    discovery_token: str | None = Depends(get_discovery_session_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> AuthResponseOut:
    """Authenticate customer and merge guest cart if present."""
    client_ip = request.client.host if request.client else "unknown"
    try:
        check_rate_limit(f"auth_login:{client_ip}", max_requests=30, window_seconds=60)
        return await authenticate_customer(
            db,
            payload,
            guest_session_token=session_token,
            guest_wishlist_token=wishlist_token,
            guest_discovery_token=discovery_token,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)
        )
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.get("/account/me", response_model=CustomerOut)
async def get_me(
    customer: Customer = Depends(get_current_customer),
) -> CustomerOut:
    """Return authenticated customer profile and saved addresses."""
    return CustomerOut.model_validate(customer)


@router.put("/account/me", response_model=CustomerOut)
async def update_me(
    payload: AccountUpdateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> CustomerOut:
    """Update authenticated customer profile or add a default address."""
    return await update_customer_profile(db, customer, payload)


@router.get("/account/orders", response_model=list[OrderOut])
async def get_my_orders(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[OrderOut]:
    """List order history for the authenticated customer."""
    return await list_orders_for_customer(db, customer.id)
