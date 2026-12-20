"""Catalog ORM models: categories, collections, products, images, and variants."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.commerce.database import CommerceBase
from app.commerce.models.department import CLOTHING_DEPARTMENT_ID

if TYPE_CHECKING:
    from app.commerce.models.department import Department
    from app.commerce.models.department_specs import (
        ProductApparelSpec,
        ProductBatch,
        ProductCurationProfile,
        ProductObjectSpec,
        ProductRitualSpec,
    )


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class Category(CommerceBase):
    """Product category (e.g., Shirts, Trousers, Outerwear)."""

    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    department_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        default=CLOTHING_DEPARTMENT_ID,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    department: Mapped["Department"] = relationship(back_populates="categories")
    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Collection(CommerceBase):
    """Editorial collection (e.g., Architectural Essentials)."""

    __tablename__ = "collections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    subtitle: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    editorial_copy: Mapped[str] = mapped_column(Text, nullable=False, default="")
    hero_image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    department_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
        default=CLOTHING_DEPARTMENT_ID,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    department: Mapped["Department | None"] = relationship(back_populates="collections")
    products: Mapped[list["Product"]] = relationship(back_populates="collection")


class Product(CommerceBase):
    """AUREN menswear product."""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price_paise >= 0", name="ck_products_price_paise_non_negative"),
        Index("ix_products_category_active", "category_id", "is_active"),
        Index("ix_products_collection_active", "collection_id", "is_active"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)
    sku_prefix: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    subtitle: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    fabric_and_care: Mapped[str] = mapped_column(Text, nullable=False, default="")
    fit_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    price_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    category_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    collection_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("collections.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    department_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        default=CLOTHING_DEPARTMENT_ID,
        index=True,
    )
    fulfillment_mode: Mapped[str] = mapped_column(
        String(32), nullable=False, default="READY_TO_WEAR", index=True
    )
    required_membership_tier: Mapped[str] = mapped_column(
        String(32), nullable=False, default="STANDARD"
    )
    approval_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="DRAFT", index=True
    )
    is_new_arrival: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    department: Mapped["Department"] = relationship(back_populates="products")
    category: Mapped["Category"] = relationship(back_populates="products")
    collection: Mapped["Collection | None"] = relationship(back_populates="products")
    apparel_spec: Mapped["ProductApparelSpec | None"] = relationship(
        back_populates="product", cascade="all, delete-orphan", uselist=False
    )
    ritual_spec: Mapped["ProductRitualSpec | None"] = relationship(
        back_populates="product", cascade="all, delete-orphan", uselist=False
    )
    object_spec: Mapped["ProductObjectSpec | None"] = relationship(
        back_populates="product", cascade="all, delete-orphan", uselist=False
    )
    curation_profile: Mapped["ProductCurationProfile | None"] = relationship(
        back_populates="product", cascade="all, delete-orphan", uselist=False
    )
    batches: Mapped[list["ProductBatch"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    images: Mapped[list["ProductImage"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductImage.display_order",
    )
    variants: Mapped[list["ProductVariant"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )


class ProductImage(CommerceBase):
    """Local editorial/product image reference for a product."""

    __tablename__ = "product_images"
    __table_args__ = (
        Index("ix_product_images_product_order", "product_id", "display_order"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    alt_text: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    color_name: Mapped[str | None] = mapped_column(String(60), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    product: Mapped["Product"] = relationship(back_populates="images")


class ProductVariant(CommerceBase):
    """Size and color variant with SKU and non-negative inventory."""

    __tablename__ = "product_variants"
    __table_args__ = (
        CheckConstraint("stock_quantity >= 0", name="ck_variants_stock_non_negative"),
        CheckConstraint(
            "price_override_paise IS NULL OR price_override_paise >= 0",
            name="ck_variants_price_override_non_negative",
        ),
        UniqueConstraint("product_id", "color_name", "size", name="uq_variant_product_color_size"),
        Index("ix_variants_product_active", "product_id", "is_active"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sku: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    color_name: Mapped[str] = mapped_column(String(60), nullable=False)
    color_hex: Mapped[str] = mapped_column(String(7), nullable=False, default="#252522")
    size: Mapped[str] = mapped_column(String(20), nullable=False)
    stock_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    price_override_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    product: Mapped["Product"] = relationship(back_populates="variants")
