"""Pydantic v2 schemas for membership tiers, entitlements, and RBAC administration."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TierCodeLiteral = Literal["STANDARD", "PRIVE", "ATELIER"]
MembershipActionLiteral = Literal["GRANT", "RENEW", "DOWNGRADE", "SUSPEND", "REVOKE"]
RoleLiteral = Literal["CUSTOMER", "CURATOR", "ATELIER_STAFF", "ADMIN"]


class MembershipTierOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    name: str
    rank: int
    entitlements: dict[str, bool]


class EffectiveMembershipOut(BaseModel):
    customer_id: str
    effective_tier: str
    tier_name: str
    rank: int
    status: str
    is_expired: bool
    expires_at: datetime | None = None
    entitlements: dict[str, bool]


class AdminMembershipUpdateIn(BaseModel):
    action: MembershipActionLiteral
    tier_code: TierCodeLiteral = "STANDARD"
    expires_at: datetime | None = None
    reason: str = Field(default="", max_length=255)


class AdminRoleUpdateIn(BaseModel):
    role: RoleLiteral
    reason: str = Field(default="", max_length=255)
