"""ORM models for AUREN Digital Wardrobe (items, private images, attributes, outfits)."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.commerce.database import CommerceBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class WardrobeItem(CommerceBase):
    """Customer-owned or verified AUREN-purchased garment/item in Digital Wardrobe."""

    __tablename__ = "wardrobe_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_type: Mapped[str] = mapped_column(String(24), nullable=False, default="CUSTOMER_OWNED")
    product_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    order_item_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("order_items.id", ondelete="SET NULL"), nullable=True
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    garment_type: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_favourite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False, default="MANUAL")
    ownership_status: Mapped[str] = mapped_column(String(32), nullable=False, default="CONFIRMED")
    ownership_history_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    images: Mapped[list["WardrobeItemImage"]] = relationship(
        back_populates="item", cascade="all, delete-orphan", order_by="WardrobeItemImage.created_at"
    )
    attributes: Mapped["WardrobeItemAttribute | None"] = relationship(
        back_populates="item", cascade="all, delete-orphan", uselist=False
    )


class WardrobeItemImage(CommerceBase):
    """Private customer garment photograph with EXIF stripping and SHA-256 tracking."""

    __tablename__ = "wardrobe_item_images"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    wardrobe_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("wardrobe_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False
    )
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hex: Mapped[str] = mapped_column(String(64), nullable=False)
    exif_stripped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    item: Mapped["WardrobeItem"] = relationship(back_populates="images")


class WardrobeItemAttribute(CommerceBase):
    """Confirmed vs AI-proposed garment attributes (material uncertain unless confirmed)."""

    __tablename__ = "wardrobe_item_attributes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    wardrobe_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("wardrobe_items.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    dominant_colors_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    pattern: Mapped[str] = mapped_column(String(64), nullable=False, default="Solid")
    silhouette: Mapped[str] = mapped_column(String(64), nullable=False, default="Regular")
    style: Mapped[str] = mapped_column(String(64), nullable=False, default="Minimal")
    visible_features_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    material: Mapped[str | None] = mapped_column(String(120), nullable=True)
    material_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ai_proposed_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    customer_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    item: Mapped["WardrobeItem"] = relationship(back_populates="attributes")


class WardrobeOutfit(CommerceBase):
    """Customer-curated outfit collection referencing wardrobe items."""

    __tablename__ = "wardrobe_outfits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    occasion: Mapped[str] = mapped_column(String(80), nullable=False, default="Everyday")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cover_image_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("wardrobe_item_images.id", ondelete="SET NULL"), nullable=True
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    items: Mapped[list["WardrobeOutfitItem"]] = relationship(
        back_populates="outfit", cascade="all, delete-orphan", order_by="WardrobeOutfitItem.sort_order"
    )


class WardrobeOutfitItem(CommerceBase):
    """Join row linking a WardrobeOutfit to a WardrobeItem."""

    __tablename__ = "wardrobe_outfit_items"
    __table_args__ = (UniqueConstraint("outfit_id", "wardrobe_item_id", name="uq_outfit_wardrobe_item"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    outfit_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("wardrobe_outfits.id", ondelete="CASCADE"), nullable=False
    )
    wardrobe_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("wardrobe_items.id", ondelete="CASCADE"), nullable=False
    )
    slot: Mapped[str] = mapped_column(String(48), nullable=False, default="main")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    outfit: Mapped["WardrobeOutfit"] = relationship(back_populates="items")
