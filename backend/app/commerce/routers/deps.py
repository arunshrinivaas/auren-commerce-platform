"""FastAPI dependencies for authentication and session-scoped cart resolution."""

from fastapi import Cookie, Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Cart, Customer
from app.commerce.services.account_service import (
    InvalidCredentialsError,
    get_customer_by_id,
)
from app.commerce.services.cart_service import get_or_create_cart
from app.commerce.services.entitlement_service import resolve_customer_entitlements
from app.core.security import decode_access_token

_bearer_scheme = HTTPBearer(auto_error=False)


def get_cart_session_token(
    x_cart_session: str | None = Header(default=None, alias="X-Cart-Session"),
    auren_cart_session: str | None = Cookie(default=None),
) -> str | None:
    """Extract guest cart session token from header or cookie."""
    token = (x_cart_session or auren_cart_session or "").strip()
    return token or None


def get_wishlist_session_token(
    x_wishlist_session: str | None = Header(default=None, alias="X-Wishlist-Session"),
    auren_wishlist_session: str | None = Cookie(default=None),
) -> str | None:
    """Extract guest wishlist session token from header or cookie."""
    token = (x_wishlist_session or auren_wishlist_session or "").strip()
    return token or None


def get_discovery_session_token(
    x_discovery_session: str | None = Header(default=None, alias="X-Discovery-Session"),
    auren_discovery_session: str | None = Cookie(default=None),
) -> str | None:
    """Extract guest discovery (recently viewed & comparison) token from header or cookie."""
    token = (x_discovery_session or auren_discovery_session or "").strip()
    return token or None


def get_concierge_session_token(
    x_concierge_session: str | None = Header(default=None, alias="X-Concierge-Session"),
    auren_concierge_session: str | None = Cookie(default=None),
) -> str | None:
    """Extract guest concierge session token from header or cookie."""
    token = (x_concierge_session or auren_concierge_session or "").strip()
    return token or None


async def get_optional_customer(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_commerce_db),
) -> Customer | None:
    """Return authenticated Customer if a valid Bearer token is provided, else None."""
    if credentials is None:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        customer_id = str(payload.get("sub", ""))
        if not customer_id:
            return None
        return await get_customer_by_id(db, customer_id)
    except (ValueError, InvalidCredentialsError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_customer(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_commerce_db),
) -> Customer:
    """Require a valid Bearer token and return the authenticated Customer."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_access_token(credentials.credentials)
        customer_id = str(payload.get("sub", ""))
        if not customer_id:
            raise ValueError("Missing subject")
        return await get_customer_by_id(db, customer_id)
    except (ValueError, InvalidCredentialsError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_active_cart(
    session_token: str | None = Depends(get_cart_session_token),
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> Cart:
    """Resolve the caller's session-isolated or customer-bound cart."""
    return await get_or_create_cart(
        db,
        session_token=session_token,
        customer_id=customer.id if customer else None,
    )


def require_roles(*allowed_roles: str):
    """FastAPI dependency enforcing DB-backed customer.role membership in allowed_roles."""

    async def _dependency(
        customer: Customer = Depends(get_current_customer),
    ) -> Customer:
        if customer.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role permissions.",
            )
        return customer

    return _dependency


def require_entitlement(capability: str):
    """FastAPI dependency enforcing server-resolved membership entitlement capability."""

    async def _dependency(
        customer: Customer = Depends(get_current_customer),
        db: AsyncSession = Depends(get_commerce_db),
    ) -> Customer:
        resolved = await resolve_customer_entitlements(db, customer.id)
        if not resolved.entitlements.get(capability, False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Membership entitlement '{capability}' is required.",
            )
        return customer

    return _dependency
