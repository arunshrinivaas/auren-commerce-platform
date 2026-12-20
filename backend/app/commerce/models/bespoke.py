"""Product configuration model supporting versioned Form and Atelier Bespoke snapshots."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.commerce.database import CommerceBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class ProductConfiguration(CommerceBase):
    """Server-validated and server-priced product configuration snapshot."""

    __tablename__ = "product_configurations"
    __table_args__ = (
        CheckConstraint(
            "computed_unit_price_paise >= 0",
            name="ck_product_configurations_price_non_negative",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    customer_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    session_token: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    base_pattern_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("form_base_patterns.id", ondelete="SET NULL"), nullable=True
    )
    pattern_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fabric_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("form_fabrics.id", ondelete="SET NULL"), nullable=True
    )
    fabric_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    measurement_profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("customer_measurement_profiles.id", ondelete="SET NULL"), nullable=True
    )
    measurement_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    commission_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("bespoke_commissions.id", ondelete="SET NULL"), nullable=True
    )
    approval_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("customer_approvals.id", ondelete="SET NULL"), nullable=True
    )
    option_catalog_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    config_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    selected_options_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    pricing_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    price_breakdown_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    computed_unit_price_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DRAFT", index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
