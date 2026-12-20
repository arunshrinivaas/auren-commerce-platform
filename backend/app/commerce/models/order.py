"""Order and order-item ORM models for AUREN commerce."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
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


class Order(CommerceBase):
    """Customer order placed through AUREN storefront."""

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("subtotal_paise >= 0", name="ck_orders_subtotal_non_negative"),
        CheckConstraint("shipping_paise >= 0", name="ck_orders_shipping_non_negative"),
        CheckConstraint("tax_paise >= 0", name="ck_orders_tax_non_negative"),
        CheckConstraint("total_paise >= 0", name="ck_orders_total_non_negative"),
        Index("ix_orders_customer_created", "customer_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    order_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    customer_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="CONFIRMED", index=True)
    payment_status: Mapped[str] = mapped_column(String(32), nullable=False, default="SIMULATED")
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    subtotal_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    shipping_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tax_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    shipping_method: Mapped[str] = mapped_column(String(60), nullable=False, default="Standard")
    shipping_address_json: Mapped[str] = mapped_column(Text, nullable=False)
    billing_address_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
    )


class OrderItem(CommerceBase):
    """Immutable snapshot of a purchased variant in an order."""

    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_items_quantity_positive"),
        CheckConstraint("unit_price_paise >= 0", name="ck_order_items_unit_price_non_negative"),
        CheckConstraint("line_total_paise >= 0", name="ck_order_items_line_total_non_negative"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    order_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    variant_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("product_variants.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    product_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    configuration_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("product_configurations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    fulfillment_mode: Mapped[str] = mapped_column(
        String(32), nullable=False, default="READY_TO_WEAR"
    )
    fulfilment_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PROCESSING"
    )
    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    pricing_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    price_breakdown_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    configuration_snapshot_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    variant_label: Mapped[str] = mapped_column(String(120), nullable=False)
    sku: Mapped[str] = mapped_column(String(80), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    line_total_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    order: Mapped["Order"] = relationship(back_populates="items")
