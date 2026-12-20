"""Secure operator CLI for bootstrapping the initial AUREN ADMIN account."""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import AsyncSessionLocal, init_commerce_db
from app.commerce.models import Customer, RoleAuditLog
from app.core.security import hash_password


async def bootstrap_admin_account(
    session: AsyncSession,
    *,
    email: str,
    password: str,
    first_name: str = "AUREN",
    last_name: str = "Administrator",
    force_promote: bool = False,
) -> Customer:
    """Create or promote the initial ADMIN account and record a RoleAuditLog."""
    normalized_email = email.strip().lower()
    existing_admin = await session.scalar(
        select(Customer).where(Customer.role == "ADMIN")
    )
    if existing_admin is not None and not force_promote:
        raise RuntimeError(
            "An ADMIN account already exists. Pass force_promote=True to add another."
        )

    customer = await session.scalar(
        select(Customer).where(Customer.email == normalized_email)
    )
    now = datetime.now(timezone.utc)
    if customer is None:
        customer = Customer(
            email=normalized_email,
            password_hash=hash_password(password),
            first_name=first_name,
            last_name=last_name,
            role="ADMIN",
            is_active=True,
        )
        session.add(customer)
        await session.flush()
        previous_role = "NONE"
    else:
        previous_role = customer.role
        customer.role = "ADMIN"

    session.add(
        RoleAuditLog(
            customer_id=customer.id,
            previous_role=previous_role,
            new_role="ADMIN",
            actor_id="SYSTEM_BOOTSTRAP",
            reason="Initial administrator bootstrap",
            created_at=now,
        )
    )
    await session.commit()
    await session.refresh(customer)
    return customer


async def _main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap AUREN ADMIN account.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--first-name", default="AUREN")
    parser.add_argument("--last-name", default="Administrator")
    parser.add_argument("--force-promote", action="store_true")
    args = parser.parse_args()

    await init_commerce_db()
    async with AsyncSessionLocal() as session:
        admin = await bootstrap_admin_account(
            session,
            email=args.email,
            password=args.password,
            first_name=args.first_name,
            last_name=args.last_name,
            force_promote=args.force_promote,
        )
        print(f"Bootstrapped ADMIN: {admin.email} (id={admin.id})")


if __name__ == "__main__":
    asyncio.run(_main())
