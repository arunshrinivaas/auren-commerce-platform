"""Pydantic v2 schemas for AUREN Digital Wardrobe (Milestone 13.1)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

WARDROBE_SECTIONS: tuple[str, ...] = (
    "Shirts",
    "T-shirts",
    "Trousers",
    "Denim",
    "Outerwear",
    "Knitwear",
    "Footwear",
    "Accessories",
    "Jewellery",
    "Bags",
    "Grooming",
)

WardrobeSourceLiteral = Literal["CUSTOMER_OWNED", "AUREN_PURCHASED"]


class WardrobeAttributesOut(BaseModel):
    dominant_colors: list[str] = Field(default_factory=list)
    pattern: str = "Solid"
    silhouette: str = "Regular"
    style: str = "Minimal"
    visible_features: list[str] = Field(default_factory=list)
    material: str | None = None
    material_confirmed: bool = False
    ai_proposed: dict | None = None
    ai_confidence: float | None = None
    customer_confirmed: bool = False


class WardrobeImageOut(BaseModel):
    id: str
    url: str
    mime_type: str
    width: int
    height: int
    exif_stripped: bool
    created_at: datetime


class WardrobeItemOut(BaseModel):
    id: str
    customer_id: str
    source_type: WardrobeSourceLiteral
    product_id: str | None = None
    product_slug: str | None = None
    product_image_path: str | None = None
    order_item_id: str | None = None
    category: str
    garment_type: str
    name: str
    notes: str = ""
    is_favourite: bool = False
    processing_status: str
    ownership_status: str = "CONFIRMED"
    ownership_history: list[dict] = Field(default_factory=list)
    is_external: bool = False
    order_number: str | None = None
    attributes: WardrobeAttributesOut
    images: list[WardrobeImageOut] = Field(default_factory=list)
    duplicate_warning: bool = False
    created_at: datetime
    updated_at: datetime


class WardrobeManualCreateIn(BaseModel):
    category: str = Field(..., min_length=2, max_length=64)
    garment_type: str = Field(..., min_length=2, max_length=80)
    name: str = Field(..., min_length=2, max_length=160)
    notes: str = Field(default="", max_length=1000)
    dominant_colors: list[str] = Field(default_factory=list)
    pattern: str = Field(default="Solid", max_length=64)
    silhouette: str = Field(default="Regular", max_length=64)
    style: str = Field(default="Minimal", max_length=64)
    visible_features: list[str] = Field(default_factory=list)
    material: str | None = Field(default=None, max_length=120)
    material_confirmed: bool = False


class WardrobeConfirmIn(BaseModel):
    category: str = Field(..., min_length=2, max_length=64)
    garment_type: str = Field(..., min_length=2, max_length=80)
    name: str = Field(..., min_length=2, max_length=160)
    dominant_colors: list[str] = Field(default_factory=list)
    pattern: str = Field(default="Solid", max_length=64)
    silhouette: str = Field(default="Regular", max_length=64)
    style: str = Field(default="Minimal", max_length=64)
    visible_features: list[str] = Field(default_factory=list)
    material: str | None = Field(default=None, max_length=120)
    material_confirmed: bool = False
    notes: str | None = Field(default=None, max_length=1000)


class WardrobeUpdateIn(BaseModel):
    category: str | None = Field(default=None, min_length=2, max_length=64)
    garment_type: str | None = Field(default=None, min_length=2, max_length=80)
    name: str | None = Field(default=None, min_length=2, max_length=160)
    notes: str | None = Field(default=None, max_length=1000)
    is_favourite: bool | None = None
    dominant_colors: list[str] | None = None
    pattern: str | None = Field(default=None, max_length=64)
    silhouette: str | None = Field(default=None, max_length=64)
    style: str | None = Field(default=None, max_length=64)
    material: str | None = Field(default=None, max_length=120)
    material_confirmed: bool | None = None


class WardrobeFromOrderItemIn(BaseModel):
    order_item_id: str = Field(..., min_length=1, max_length=64)
    notes: str = Field(default="", max_length=1000)
    guest_receipt_token: str | None = Field(default=None, max_length=256)


class WardrobeCompletenessOut(BaseModel):
    total_items: int
    confirmed_items: int
    section_counts: dict[str, int]
    missing_core_sections: list[str]


class WardrobeListOut(BaseModel):
    items: list[WardrobeItemOut]
    completeness: WardrobeCompletenessOut
    wardrobe_storage_consent: bool


class WardrobeOutfitCreateIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    occasion: str = Field(default="Everyday", max_length=80)
    notes: str = Field(default="", max_length=1000)
    wardrobe_item_ids: list[str] = Field(..., min_length=1)


class WardrobeOutfitUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    occasion: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=1000)
    wardrobe_item_ids: list[str] | None = None


class WardrobeOutfitOut(BaseModel):
    id: str
    customer_id: str
    name: str
    occasion: str
    notes: str
    cover_image_id: str | None = None
    items: list[WardrobeItemOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
