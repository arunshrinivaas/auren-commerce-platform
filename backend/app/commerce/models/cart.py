"""Shopping cart and line-item ORM models."""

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
    from app.commerce.models.bespoke import ProductConfiguration


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class Cart(CommerceBase):
    """Shopping bag associated with a guest session token or customer."""

    __tablename__ = "carts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    session_token: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    customer_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart",
        cascade="all, delete-orphan",
    )


class CartItem(CommerceBase):
    """Line item inside a shopping cart."""

    __tablename__ = "cart_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_cart_items_quantity_positive"),
        CheckConstraint("unit_price_paise >= 0", name="ck_cart_items_unit_price_non_negative"),
        CheckConstraint(
            "(variant_id IS NOT NULL AND configuration_id IS NULL) OR "
            "(variant_id IS NULL AND configuration_id IS NOT NULL)",
            name="ck_cart_items_variant_xor_config",
        ),
        Index(
            "uq_cart_items_rtw",
            "cart_id",
            "variant_id",
            unique=True,
            sqlite_where=text("variant_id IS NOT NULL"),
        ),
        Index(
            "uq_cart_items_config",
            "cart_id",
            "configuration_id",
            unique=True,
            sqlite_where=text("configuration_id IS NOT NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    cart_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("carts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    variant_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("product_variants.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    configuration_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("product_configurations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit_price_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    cart: Mapped["Cart"] = relationship(back_populates="items")
    configuration: Mapped["ProductConfiguration | None"] = relationship()
