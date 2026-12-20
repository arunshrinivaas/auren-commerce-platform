"""Server-authoritative membership resolution and RBAC admin services."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Customer,
    CustomerMembership,
    MembershipAuditLog,
    MembershipTier,
    RoleAuditLog,
)
from app.commerce.models.membership import DEFAULT_MEMBERSHIP_TIERS
from app.commerce.schemas.membership import (
    AdminMembershipUpdateIn,
    AdminRoleUpdateIn,
    EffectiveMembershipOut,
    MembershipTierOut,
)

STANDARD_FALLBACK_ENTITLEMENTS: dict[str, bool] = json.loads(
    DEFAULT_MEMBERSHIP_TIERS[0]["entitlements_json"]
)


class MembershipError(ValueError):
    """Raised on invalid membership or role administrative operations."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


async def list_membership_tiers(session: AsyncSession) -> list[MembershipTierOut]:
    rows = (
        await session.scalars(
            select(MembershipTier)
            .where(MembershipTier.is_active.is_(True))
            .order_by(MembershipTier.rank.asc())
        )
    ).all()
    return [
        MembershipTierOut(
            code=r.code,
            name=r.name,
            rank=r.rank,
            entitlements=json.loads(r.entitlements_json or "{}"),
        )
        for r in rows
    ]


async def resolve_customer_entitlements(
    session: AsyncSession,
    customer_id: str,
) -> EffectiveMembershipOut:
    """Deterministically resolve effective membership entitlements (pure read-only)."""
    now = _utcnow()
    active_rows = (
        await session.scalars(
            select(CustomerMembership)
            .join(MembershipTier, CustomerMembership.tier_code == MembershipTier.code)
            .where(
                CustomerMembership.customer_id == customer_id,
                CustomerMembership.status == "ACTIVE",
            )
            .options(selectinload(CustomerMembership.tier))
            .order_by(MembershipTier.rank.desc(), CustomerMembership.updated_at.desc())
        )
    ).all()

    if not active_rows:
        return EffectiveMembershipOut(
            customer_id=customer_id,
            effective_tier="STANDARD",
            tier_name="AUREN Standard",
            rank=0,
            status="ACTIVE",
            is_expired=False,
            expires_at=None,
            entitlements=dict(STANDARD_FALLBACK_ENTITLEMENTS),
        )

    top = active_rows[0]
    exp = _as_utc(top.expires_at)
    if exp is not None and exp <= now:
        return EffectiveMembershipOut(
            customer_id=customer_id,
            effective_tier="STANDARD",
            tier_name="AUREN Standard",
            rank=0,
            status="EXPIRED",
            is_expired=True,
            expires_at=exp,
            entitlements=dict(STANDARD_FALLBACK_ENTITLEMENTS),
        )

    return EffectiveMembershipOut(
        customer_id=customer_id,
        effective_tier=top.tier.code,
        tier_name=top.tier.name,
        rank=top.tier.rank,
        status=top.status,
        is_expired=False,
        expires_at=exp,
        entitlements=json.loads(top.tier.entitlements_json or "{}"),
    )


async def admin_update_membership(
    session: AsyncSession,
    *,
    customer_id: str,
    admin_id: str,
    payload: AdminMembershipUpdateIn,
) -> EffectiveMembershipOut:
    """Grant, renew, downgrade, suspend, or revoke a customer's membership with audit log."""
    customer = await session.scalar(select(Customer).where(Customer.id == customer_id))
    if customer is None:
        raise MembershipError("Target customer not found.")

    tier = await session.scalar(
        select(MembershipTier).where(MembershipTier.code == payload.tier_code)
    )
    if tier is None:
        raise MembershipError(f"Unknown membership tier '{payload.tier_code}'.")

    now = _utcnow()
    existing_active = (
        await session.scalars(
            select(CustomerMembership).where(
                CustomerMembership.customer_id == customer_id,
                CustomerMembership.status == "ACTIVE",
            )
        )
    ).all()

    previous_tier = existing_active[0].tier_code if existing_active else "STANDARD"

    if payload.action in ("SUSPEND", "REVOKE"):
        new_status = "SUSPENDED" if payload.action == "SUSPEND" else "REVOKED"
        for row in existing_active:
            row.status = new_status
            row.granted_by_admin_id = admin_id
            row.reason = payload.reason
            row.updated_at = now
        session.add(
            MembershipAuditLog(
                customer_id=customer_id,
                previous_tier=previous_tier,
                new_tier="STANDARD",
                action=payload.action,
                actor_id=admin_id,
                reason=payload.reason,
                created_at=now,
            )
        )
        await session.commit()
        return await resolve_customer_entitlements(session, customer_id)

    # GRANT / RENEW / DOWNGRADE: supersede any existing ACTIVE row first
    for row in existing_active:
        row.status = "SUPERSEDED"
        row.updated_at = now
    await session.flush()

    membership = CustomerMembership(
        customer_id=customer_id,
        tier_code=payload.tier_code,
        status="ACTIVE",
        started_at=now,
        expires_at=_as_utc(payload.expires_at),
        granted_by_admin_id=admin_id,
        reason=payload.reason,
        created_at=now,
        updated_at=now,
    )
    session.add(membership)
    session.add(
        MembershipAuditLog(
            customer_id=customer_id,
            previous_tier=previous_tier,
            new_tier=payload.tier_code,
            action=payload.action,
            actor_id=admin_id,
            reason=payload.reason,
            created_at=now,
        )
    )
    await session.commit()
    return await resolve_customer_entitlements(session, customer_id)


async def admin_update_role(
    session: AsyncSession,
    *,
    customer_id: str,
    admin_id: str,
    payload: AdminRoleUpdateIn,
) -> dict[str, str]:
    """Assign a customer RBAC role and record an immutable RoleAuditLog."""
    customer = await session.scalar(select(Customer).where(Customer.id == customer_id))
    if customer is None:
        raise MembershipError("Target customer not found.")

    previous_role = customer.role
    customer.role = payload.role
    session.add(
        RoleAuditLog(
            customer_id=customer_id,
            previous_role=previous_role,
            new_role=payload.role,
            actor_id=admin_id,
            reason=payload.reason,
            created_at=_utcnow(),
        )
    )
    await session.commit()
    return {
        "customer_id": customer.id,
        "previous_role": previous_role,
        "new_role": customer.role,
    }
