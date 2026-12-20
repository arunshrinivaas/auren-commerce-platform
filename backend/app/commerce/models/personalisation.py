"""Personalisation Profile and Consented Behavioural Event ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.commerce.database import CommerceBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class CustomerPersonalisationProfileModel(CommerceBase):
    """Explicit customer style/fit/budget preferences (never silently overwritten by inferred behaviour)."""

    __tablename__ = "customer_personalisation_profiles"

    customer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("customers.id", ondelete="CASCADE"),
        primary_key=True,
    )
    personalisation_consent: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    behavioural_consent: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    preferred_categories_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    preferred_colors_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    preferred_styles_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    preferred_fits_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    preferred_occasions_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    excluded_categories_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    excluded_product_ids_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    excluded_colors_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    preferred_materials_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    appearance_preferences_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="{}"
    )
    preferred_units: Mapped[str] = mapped_column(
        String(8), nullable=False, default="cm"
    )
    preferred_sizes_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="{}"
    )
    attribute_provenance_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="{}"
    )
    budget_min_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    budget_max_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fit_profile_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class BehaviouralEventModel(CommerceBase):
    """Consented, deduplicated, retention-bounded behavioural interaction event."""

    __tablename__ = "behavioural_events"
    __table_args__ = (
        UniqueConstraint(
            "customer_id", "dedup_key", name="uq_behavioural_event_dedup"
        ),
        Index(
            "ix_behavioural_events_customer_created", "customer_id", "created_at"
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    customer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    product_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    category_slug: Mapped[str | None] = mapped_column(String(80), nullable=True)
    search_query: Mapped[str | None] = mapped_column(String(200), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    dedup_key: Mapped[str | None] = mapped_column(String(120), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
