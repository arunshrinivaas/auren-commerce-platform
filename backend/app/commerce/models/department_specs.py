"""Department-specific product extension, curation, and batch inventory ORM models."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.commerce.database import CommerceBase

if TYPE_CHECKING:
    from app.commerce.models.catalog import Product


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class ProductApparelSpec(CommerceBase):
    """Clothing and Form apparel-specific attributes."""

    __tablename__ = "product_apparel_specs"

    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    silhouette: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    fabric_composition: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    gsm_weight: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weave_type: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    fit_profile: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    care_instructions: Mapped[str] = mapped_column(Text, nullable=False, default="")

    product: Mapped["Product"] = relationship(back_populates="apparel_spec")


class ProductRitualSpec(CommerceBase):
    """AUREN Rituals skincare and grooming attributes."""

    __tablename__ = "product_ritual_specs"

    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    skin_type: Mapped[str] = mapped_column(String(120), nullable=False, default="All")
    formulation_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    key_actives_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    volume_ml: Mapped[int | None] = mapped_column(Integer, nullable=True)
    scent_profile: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    usage_ritual: Mapped[str] = mapped_column(Text, nullable=False, default="")
    shelf_life_months: Mapped[int | None] = mapped_column(Integer, nullable=True)

    product: Mapped["Product"] = relationship(back_populates="ritual_spec")


class ProductObjectSpec(CommerceBase):
    """AUREN Objects and Atelier craftsmanship attributes."""

    __tablename__ = "product_object_specs"

    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    material_origin: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    dimensions_mm: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    weight_grams: Mapped[int | None] = mapped_column(Integer, nullable=True)
    finish: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    craft_technique: Mapped[str] = mapped_column(String(200), nullable=False, default="")

    product: Mapped["Product"] = relationship(back_populates="object_spec")


class ProductCurationProfile(CommerceBase):
    """Product differentiation fingerprint and editorial approval metadata."""

    __tablename__ = "product_curation_profiles"

    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    design_identity_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    functional_purpose: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    construction_signature: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    silhouette_code: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    material_fingerprint: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    similarity_score_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    flagged_similar_product_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    approval_status: Mapped[str] = mapped_column(String(32), nullable=False, default="DRAFT")
    reviewer_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    review_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    product: Mapped["Product"] = relationship(back_populates="curation_profile")


class ProductBatch(CommerceBase):
    """Batch and expiry tracking for FEFO inventory (AUREN Rituals)."""

    __tablename__ = "product_batches"
    __table_args__ = (
        CheckConstraint("initial_units >= 0", name="ck_product_batches_initial_non_negative"),
        CheckConstraint("remaining_units >= 0", name="ck_product_batches_remaining_non_negative"),
        Index("ix_product_batches_product_expiry", "product_id", "expires_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    variant_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("product_variants.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    batch_code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    manufactured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    initial_units: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    remaining_units: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    product: Mapped["Product"] = relationship(back_populates="batches")
