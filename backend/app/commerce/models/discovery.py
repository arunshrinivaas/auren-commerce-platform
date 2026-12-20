"""Recently Viewed and Product Comparison ORM models."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.commerce.database import CommerceBase

if TYPE_CHECKING:
    from app.commerce.models.catalog import Product


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class RecentlyViewedItem(CommerceBase):
    """Tracks recently viewed products for a customer or guest."""

    __tablename__ = "recently_viewed_items"
    __table_args__ = (
        CheckConstraint(
            "(customer_id IS NOT NULL AND guest_token IS NULL) OR "
            "(customer_id IS NULL AND guest_token IS NOT NULL)",
            name="ck_recently_viewed_owner_xor",
        ),
        Index(
            "uq_recently_viewed_customer_prod",
            "customer_id",
            "product_id",
            unique=True,
            sqlite_where=text("customer_id IS NOT NULL"),
        ),
        Index(
            "uq_recently_viewed_guest_prod",
            "guest_token",
            "product_id",
            unique=True,
            sqlite_where=text("guest_token IS NOT NULL"),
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
        String(128),
        nullable=True,
        index=True,
    )
    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    viewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, index=True
    )

    product: Mapped["Product"] = relationship()


class ComparisonItem(CommerceBase):
    """Stores up to 4 products selected for side-by-side comparison."""

    __tablename__ = "comparison_items"
    __table_args__ = (
        CheckConstraint(
            "(customer_id IS NOT NULL AND guest_token IS NULL) OR "
            "(customer_id IS NULL AND guest_token IS NOT NULL)",
            name="ck_comparison_owner_xor",
        ),
        Index(
            "uq_comparison_customer_prod",
            "customer_id",
            "product_id",
            unique=True,
            sqlite_where=text("customer_id IS NOT NULL"),
        ),
        Index(
            "uq_comparison_guest_prod",
            "guest_token",
            "product_id",
            unique=True,
            sqlite_where=text("guest_token IS NOT NULL"),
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
        String(128),
        nullable=True,
        index=True,
    )
    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    product: Mapped["Product"] = relationship()
