"""Membership tier, customer membership, and audit log ORM models."""

import json
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.commerce.database import CommerceBase

if TYPE_CHECKING:
    from app.commerce.models.customer import Customer

DEFAULT_MEMBERSHIP_TIERS = (
    {
        "code": "STANDARD",
        "name": "AUREN Standard",
        "rank": 0,
        "entitlements_json": json.dumps(
            {
                "can_shop_standard": True,
                "can_access_basic_form": True,
                "can_access_premium_form": False,
                "can_request_bespoke_consultation": False,
                "can_access_atelier_personalisation": False,
            }
        ),
    },
    {
        "code": "PRIVE",
        "name": "AUREN Privé",
        "rank": 10,
        "entitlements_json": json.dumps(
            {
                "can_shop_standard": True,
                "can_access_basic_form": True,
                "can_access_premium_form": True,
                "can_request_bespoke_consultation": True,
                "can_access_atelier_personalisation": False,
            }
        ),
    },
    {
        "code": "ATELIER",
        "name": "AUREN Atelier",
        "rank": 20,
        "entitlements_json": json.dumps(
            {
                "can_shop_standard": True,
                "can_access_basic_form": True,
                "can_access_premium_form": True,
                "can_request_bespoke_consultation": True,
                "can_access_atelier_personalisation": True,
            }
        ),
    },
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class MembershipTier(CommerceBase):
    """Server-authoritative membership tier and entitlement definition."""

    __tablename__ = "membership_tiers"

    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    entitlements_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    memberships: Mapped[list["CustomerMembership"]] = relationship(back_populates="tier")


class CustomerMembership(CommerceBase):
    """Customer membership assignment and lifecycle state."""

    __tablename__ = "customer_memberships"
    __table_args__ = (
        Index("ix_customer_memberships_customer_status", "customer_id", "status"),
        Index(
            "uq_customer_memberships_one_active",
            "customer_id",
            unique=True,
            sqlite_where=text("status = 'ACTIVE'"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    customer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tier_code: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("membership_tiers.code", ondelete="RESTRICT"),
        nullable=False,
        default="STANDARD",
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE", index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    granted_by_admin_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reason: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    customer: Mapped["Customer"] = relationship(back_populates="memberships")
    tier: Mapped["MembershipTier"] = relationship(back_populates="memberships")


class MembershipAuditLog(CommerceBase):
    """Immutable audit log of membership tier and status changes."""

    __tablename__ = "membership_audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    customer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    previous_tier: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reason: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class RoleAuditLog(CommerceBase):
    """Immutable audit log of customer RBAC role changes."""

    __tablename__ = "role_audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    customer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    previous_role: Mapped[str] = mapped_column(String(32), nullable=False)
    new_role: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reason: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
