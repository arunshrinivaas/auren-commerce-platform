"""Pydantic v2 schemas for AUREN AI Outfit Visualizer (Milestone 13.3)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

SUPPORTED_SCENES: tuple[str, ...] = (
    "Warm Stone Studio",
    "Evening Architectural",
    "Tailored Daylight",
)

SUPPORTED_VISUAL_STYLES: tuple[str, ...] = (
    "Editorial Minimal",
    "Structured Tailoring",
    "Relaxed Contemporary",
)


class VisualizerComposeIn(BaseModel):
    title: str = Field(default="Curated Outfit Composition", min_length=2, max_length=160)
    stylist_outfit_id: str | None = None
    product_ids: list[str] = Field(default_factory=list)
    wardrobe_item_ids: list[str] = Field(default_factory=list)
    scene: str = Field(default="Warm Stone Studio", max_length=80)
    visual_style: str = Field(default="Editorial Minimal", max_length=80)


class VisualizerGenerateIn(VisualizerComposeIn):
    idempotency_key: str | None = Field(default=None, max_length=128)


class VisualizerResolvedItemOut(BaseModel):
    source: Literal["CATALOGUE", "WARDROBE"]
    item_id: str
    slug: str | None = None
    name: str
    category: str
    colors: list[str] = Field(default_factory=list)
    image_url: str | None = None
    is_purchasable: bool | None = None


class VisualizerComposeOut(BaseModel):
    title: str
    scene: str
    visual_style: str
    resolved_items: list[VisualizerResolvedItemOut]
    prompt_text: str
    disclosure: str


class VisualizerOut(BaseModel):
    id: str
    customer_id: str
    trace_id: str | None = None
    stylist_outfit_id: str | None = None
    title: str
    scene: str
    visual_style: str
    resolved_items: list[VisualizerResolvedItemOut]
    prompt_text: str
    provider_name: str
    model_name: str
    generation_status: Literal["GENERATED", "FALLBACK_COMPOSITION", "FAILED"]
    is_ai_generated: bool
    generated_image_url: str | None = None
    disclosure: str
    is_saved: bool
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
