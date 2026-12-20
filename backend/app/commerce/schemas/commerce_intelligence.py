"""Pydantic v2 schemas for Milestone 14.4 Commerce Intelligence."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CommerceProductRecOut(BaseModel):
    product_id: str
    slug: str
    name: str
    subtitle: str
    category_slug: str
    category_name: str
    price_paise: int
    currency: str = "INR"
    primary_image_path: str | None = None
    reason: str
    owned_in_wardrobe: bool = False


class CommerceDiscoverOut(BaseModel):
    mode: Literal[
        "similar", "alternatives", "cross_category", "occasion", "new_arrivals"
    ]
    items: list[CommerceProductRecOut] = Field(default_factory=list)


class CompleteLookOut(BaseModel):
    anchor_product_id: str
    anchor_product_name: str
    items: list[CommerceProductRecOut] = Field(default_factory=list)
    owned_matching_count: int = 0


class CartInsightNoticeOut(BaseModel):
    kind: Literal["INCOMPLETE_OUTFIT", "CONFIG_CHECK", "FIT_GUIDANCE", "CARE_NOTE"]
    message: str


class CartIntelligenceOut(BaseModel):
    item_count: int
    notices: list[CartInsightNoticeOut] = Field(default_factory=list)
    complementary_items: list[CommerceProductRecOut] = Field(default_factory=list)


class ReplenishmentCandidateOut(BaseModel):
    product_id: str
    slug: str
    name: str
    volume_ml: int | None = None
    shelf_life_months: int | None = None
    usage_ritual: str = ""
    note: str


class PostPurchaseInsightsOut(BaseModel):
    purchased_count: int
    replenishment_candidates: list[ReplenishmentCandidateOut] = Field(
        default_factory=list
    )
    complementary_items: list[CommerceProductRecOut] = Field(default_factory=list)
    styling_note: str
