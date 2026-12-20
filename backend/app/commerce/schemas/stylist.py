"""Pydantic v2 schemas for AUREN Personal Stylist Agent (Milestone 13.2)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class StylistRecommendIn(BaseModel):
    prompt: str = Field(..., min_length=2, max_length=1500)
    occasion: str | None = Field(default=None, max_length=80)
    weather: str | None = Field(default=None, max_length=80)
    location: str | None = Field(default=None, max_length=80)
    budget_max_inr: int | None = Field(default=None, gt=0)
    preferred_colors: list[str] = Field(default_factory=list)
    idempotency_key: str | None = Field(default=None, max_length=128)


class StylistSlotItemOut(BaseModel):
    slot: str
    status: Literal["OWNED", "GAP"]
    wardrobe_item_id: str | None = None
    name: str
    category: str
    colors: list[str] = Field(default_factory=list)
    image_url: str | None = None
    attribute_confirmed: bool = False


class StylistProductRecOut(BaseModel):
    product_id: str
    slug: str
    name: str
    category_name: str
    price_paise: int
    currency: str = "INR"
    is_purchasable: bool = True
    primary_image_path: str | None = None
    available_colors: list[str] = Field(default_factory=list)
    complement_reason: str
    recommended_size: str | None = None
    fit_note: str | None = None


class StylistOutfitOut(BaseModel):
    outfit_id: str
    name: str
    occasion_suitability: str
    formality_level: str
    top: StylistSlotItemOut
    bottom: StylistSlotItemOut
    footwear: StylistSlotItemOut
    outerwear: StylistSlotItemOut | None = None
    accessories: list[StylistSlotItemOut] = Field(default_factory=list)
    colour_coordination: str
    styling_explanation: str
    suitability_score: float
    score_basis: str
    missing_pieces: list[str] = Field(default_factory=list)
    recommended_products: list[StylistProductRecOut] = Field(default_factory=list)
    saved_wardrobe_outfit_id: str | None = None


class StylistRecommendOut(BaseModel):
    recommendation_id: str
    trace_id: str
    occasion: str
    formality_level: str
    clarification_note: str | None = None
    assumptions: list[str] = Field(default_factory=list)
    wardrobe_items_considered: int
    outfits: list[StylistOutfitOut]
    created_at: datetime


class StylistSaveOutfitOut(BaseModel):
    stylist_outfit_id: str
    wardrobe_outfit_id: str
    name: str
    item_count: int
