"""Wishlist and Saved Collections ORM models."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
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


class SavedCollection(CommerceBase):
    """Customer or guest saved collection (including default Wishlist)."""

    __tablename__ = "saved_collections"
    __table_args__ = (
        CheckConstraint(
            "(customer_id IS NOT NULL AND guest_token IS NULL) OR "
            "(customer_id IS NULL AND guest_token IS NOT NULL)",
            name="ck_saved_collections_owner_xor",
        ),
        Index(
            "uq_saved_collections_customer_default",
            "customer_id",
            unique=True,
            sqlite_where=text("customer_id IS NOT NULL AND is_default = 1"),
        ),
        Index(
            "uq_saved_collections_guest_default",
            "guest_token",
            unique=True,
            sqlite_where=text("guest_token IS NOT NULL AND is_default = 1"),
        ),
        Index(
            "uq_saved_collections_customer_name",
            "customer_id",
            text("lower(name)"),
            unique=True,
            sqlite_where=text("customer_id IS NOT NULL"),
        ),
        Index(
            "uq_saved_collections_guest_name",
            "guest_token",
            text("lower(name)"),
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
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    items: Mapped[list["SavedCollectionItem"]] = relationship(
        back_populates="collection",
        cascade="all, delete-orphan",
        order_by="SavedCollectionItem.created_at.desc()",
    )


class SavedCollectionItem(CommerceBase):
    """Product saved inside a SavedCollection."""

    __tablename__ = "saved_collection_items"
    __table_args__ = (
        UniqueConstraint(
            "collection_id",
            "product_id",
            name="uq_saved_collection_items_prod",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    collection_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("saved_collections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    collection: Mapped["SavedCollection"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()
