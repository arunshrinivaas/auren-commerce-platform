"""Customer authentication and account management service."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import Customer, CustomerAddress
from app.commerce.schemas import (
    AccountUpdateIn,
    AuthResponseOut,
    CustomerOut,
    LoginIn,
    RegisterIn,
    TokenOut,
)
from app.commerce.services.cart_service import merge_guest_cart_into_customer
from app.commerce.services.wishlist_service import merge_guest_wishlist_into_customer
from app.commerce.services.discovery_service import merge_guest_discovery_into_customer
from app.core.security import create_access_token, hash_password, verify_password


class EmailAlreadyRegisteredError(Exception):
    """Raised when registering with an email that already exists."""


class InvalidCredentialsError(Exception):
    """Raised when email or password verification fails."""


async def register_customer(
    session: AsyncSession,
    payload: RegisterIn,
    *,
    guest_session_token: str | None = None,
    guest_wishlist_token: str | None = None,
    guest_discovery_token: str | None = None,
) -> AuthResponseOut:
    """Register a new customer with Argon2 password hashing and issue a JWT."""
    normalized_email = payload.email.strip().lower()
    existing = await session.scalar(
        select(Customer.id).where(Customer.email == normalized_email)
    )
    if existing is not None:
        raise EmailAlreadyRegisteredError("An account with this email already exists.")

    customer = Customer(
        email=normalized_email,
        password_hash=hash_password(payload.password),
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        role="CUSTOMER",
        is_active=True,
    )
    session.add(customer)
    await session.commit()

    await merge_guest_cart_into_customer(
        session,
        guest_session_token=guest_session_token,
        customer_id=customer.id,
    )
    await merge_guest_wishlist_into_customer(
        session,
        guest_token=guest_wishlist_token,
        customer_id=customer.id,
    )
    await merge_guest_discovery_into_customer(
        session,
        guest_token=guest_discovery_token,
        customer_id=customer.id,
    )

    loaded = await get_customer_by_id(session, customer.id)
    token, expires_in = create_access_token(
        subject=customer.id,
        extra_claims={"email": customer.email},
    )
    return AuthResponseOut(
        token=TokenOut(access_token=token, expires_in=expires_in),
        customer=CustomerOut.model_validate(loaded),
    )


async def authenticate_customer(
    session: AsyncSession,
    payload: LoginIn,
    *,
    guest_session_token: str | None = None,
    guest_wishlist_token: str | None = None,
    guest_discovery_token: str | None = None,
) -> AuthResponseOut:
    """Verify credentials, optionally merge guest cart, and issue a JWT."""
    normalized_email = payload.email.strip().lower()
    customer = await session.scalar(
        select(Customer)
        .where(Customer.email == normalized_email, Customer.is_active.is_(True))
        .options(selectinload(Customer.addresses))
    )
    if customer is None or not verify_password(payload.password, customer.password_hash):
        raise InvalidCredentialsError("Invalid email or password.")

    await merge_guest_cart_into_customer(
        session,
        guest_session_token=guest_session_token,
        customer_id=customer.id,
    )
    await merge_guest_wishlist_into_customer(
        session,
        guest_token=guest_wishlist_token,
        customer_id=customer.id,
    )
    await merge_guest_discovery_into_customer(
        session,
        guest_token=guest_discovery_token,
        customer_id=customer.id,
    )

    loaded = await get_customer_by_id(session, customer.id)
    token, expires_in = create_access_token(
        subject=customer.id,
        extra_claims={"email": customer.email},
    )
    return AuthResponseOut(
        token=TokenOut(access_token=token, expires_in=expires_in),
        customer=CustomerOut.model_validate(loaded),
    )


async def get_customer_by_id(session: AsyncSession, customer_id: str) -> Customer:
    """Fetch an active customer with saved addresses."""
    customer = await session.scalar(
        select(Customer)
        .where(Customer.id == customer_id, Customer.is_active.is_(True))
        .options(selectinload(Customer.addresses))
    )
    if customer is None:
        raise InvalidCredentialsError("Customer account not found.")
    return customer


async def update_customer_profile(
    session: AsyncSession,
    customer: Customer,
    payload: AccountUpdateIn,
) -> CustomerOut:
    """Update customer profile fields and/or default address."""
    if payload.first_name is not None:
        customer.first_name = payload.first_name.strip()
    if payload.last_name is not None:
        customer.last_name = payload.last_name.strip()
    if payload.phone is not None:
        customer.phone = payload.phone.strip() or None

    if payload.default_address is not None:
        addr_in = payload.default_address
        if addr_in.is_default:
            for existing_addr in customer.addresses:
                existing_addr.is_default = False

        session.add(
            CustomerAddress(
                customer_id=customer.id,
                label=addr_in.label.strip(),
                recipient_name=addr_in.recipient_name.strip(),
                line1=addr_in.line1.strip(),
                line2=addr_in.line2.strip() if addr_in.line2 else None,
                city=addr_in.city.strip(),
                state=addr_in.state.strip(),
                postal_code=addr_in.postal_code.strip(),
                country=addr_in.country.upper(),
                phone=addr_in.phone.strip() if addr_in.phone else None,
                is_default=addr_in.is_default,
            )
        )

    await session.commit()
    await session.refresh(customer, ["addresses"])
    return CustomerOut.model_validate(customer)
