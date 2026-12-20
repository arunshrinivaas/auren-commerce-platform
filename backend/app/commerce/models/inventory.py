"""Auditable append-only inventory movement ledger model."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, event
from sqlalchemy.orm import Mapped, mapped_column

from app.commerce.database import CommerceBase


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class InventoryMovement(CommerceBase):
    """Immutable ledger entry for every stock receipt or adjustment."""

    __tablename__ = "inventory_movements"
    __table_args__ = (
        Index("ix_inventory_movements_variant_created", "variant_id", "created_at"),
        Index("ix_inventory_movements_product_created", "product_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    variant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sku: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    movement_type: Mapped[str] = mapped_column(String(32), nullable=False, default="RECEIPT")
    quantity_change: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_stock_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    resulting_stock_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    actor_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )


@event.listens_for(InventoryMovement, "before_update")
def _prevent_inventory_movement_update(*_args, **_kwargs) -> None:
    raise ValueError("InventoryMovement records are append-only and cannot be modified.")


@event.listens_for(InventoryMovement, "before_delete")
def _prevent_inventory_movement_delete(*_args, **_kwargs) -> None:
    raise ValueError("InventoryMovement records are append-only and cannot be deleted.")
