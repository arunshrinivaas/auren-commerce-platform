"""Conversational Concierge session, bounded message history, and consented preferences ORM models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.commerce.database import CommerceBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class ConciergeSession(CommerceBase):
    """Bounded conversational session isolated per customer or guest token."""

    __tablename__ = "concierge_sessions"
    __table_args__ = (
        CheckConstraint(
            "(customer_id IS NOT NULL AND guest_token IS NULL) OR "
            "(customer_id IS NULL AND guest_token IS NOT NULL)",
            name="ck_concierge_sessions_owner_xor",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    customer_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    guest_token: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True
    )
    session_memory_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    messages: Mapped[list["ConciergeMessage"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ConciergeMessage.created_at.asc()",
    )


class ConciergeMessage(CommerceBase):
    """Individual turn inside a ConciergeSession (never stores measurements or secrets)."""

    __tablename__ = "concierge_messages"
    __table_args__ = (
        Index("ix_concierge_messages_session_id", "session_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("concierge_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    referenced_slugs_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    tools_used_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    session: Mapped["ConciergeSession"] = relationship(back_populates="messages")


class ConciergePreference(CommerceBase):
    """Explicitly consented persistent style preferences for authenticated customers."""

    __tablename__ = "concierge_preferences"

    customer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("customers.id", ondelete="CASCADE"),
        primary_key=True,
    )
    consent_granted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    preferred_department: Mapped[str | None] = mapped_column(String(64), nullable=True)
    preferred_style: Mapped[str | None] = mapped_column(String(80), nullable=True)
    preferred_occasion: Mapped[str | None] = mapped_column(String(80), nullable=True)
    color_preferences_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    budget_max_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
