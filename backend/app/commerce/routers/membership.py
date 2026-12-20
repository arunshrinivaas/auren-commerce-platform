"""Membership entitlement and RBAC administrative endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer, require_roles
from app.commerce.schemas.membership import (
    AdminMembershipUpdateIn,
    AdminRoleUpdateIn,
    EffectiveMembershipOut,
    MembershipTierOut,
)
from app.commerce.services.entitlement_service import (
    MembershipError,
    admin_update_membership,
    admin_update_role,
    list_membership_tiers,
    resolve_customer_entitlements,
)

router = APIRouter(tags=["membership"])


@router.get("/membership/tiers", response_model=list[MembershipTierOut])
async def get_tiers(
    db: AsyncSession = Depends(get_commerce_db),
) -> list[MembershipTierOut]:
    return await list_membership_tiers(db)


@router.get("/membership/me", response_model=EffectiveMembershipOut)
async def get_my_membership(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> EffectiveMembershipOut:
    return await resolve_customer_entitlements(db, customer.id)


@router.post(
    "/admin/memberships/{customer_id}",
    response_model=EffectiveMembershipOut,
)
async def update_customer_membership(
    customer_id: str,
    payload: AdminMembershipUpdateIn,
    admin: Customer = Depends(require_roles("ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> EffectiveMembershipOut:
    try:
        return await admin_update_membership(
            db,
            customer_id=customer_id,
            admin_id=admin.id,
            payload=payload,
        )
    except MembershipError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/admin/customers/{customer_id}/role")
async def update_customer_role(
    customer_id: str,
    payload: AdminRoleUpdateIn,
    admin: Customer = Depends(require_roles("ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, str]:
    try:
        return await admin_update_role(
            db,
            customer_id=customer_id,
            admin_id=admin.id,
            payload=payload,
        )
    except MembershipError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
