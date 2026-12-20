"""Pydantic v2 schemas for Milestone 14.3 Personalisation Engine."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

EventTypeLiteral = Literal[
    "PRODUCT_VIEW",
    "PRODUCT_SEARCH",
    "WISHLIST_ADD",
    "WISHLIST_REMOVE",
    "COMPARE_ADD",
    "CART_ADD",
    "CART_REMOVE",
    "PURCHASE",
    "OUTFIT_SAVE",
    "STYLIST_INTERACTION",
    "ASSISTANT_INTERACTION",
]


class AttributeProvenanceOut(BaseModel):
    source: str = "CUSTOMER_CONFIRMED"
    is_validated: bool = True
    confidence: float = 1.0
    updated_at: datetime | None = None
    impact_explanation: str = ""


class PersonalisationProfileOut(BaseModel):
    customer_id: str
    personalisation_consent: bool
    behavioural_consent: bool
    preferred_categories: list[str] = Field(default_factory=list)
    preferred_colors: list[str] = Field(default_factory=list)
    excluded_colors: list[str] = Field(default_factory=list)
    preferred_styles: list[str] = Field(default_factory=list)
    preferred_materials: list[str] = Field(default_factory=list)
    preferred_fits: list[str] = Field(default_factory=list)
    preferred_occasions: list[str] = Field(default_factory=list)
    excluded_categories: list[str] = Field(default_factory=list)
    excluded_product_ids: list[str] = Field(default_factory=list)
    appearance_preferences: dict[str, str] = Field(default_factory=dict)
    preferred_units: Literal["cm", "in"] = "cm"
    preferred_sizes: dict[str, str] = Field(default_factory=dict)
    attribute_provenance: dict[str, AttributeProvenanceOut] = Field(default_factory=dict)
    completeness_percent: int = 0
    confirmed_count: int = 0
    inferred_count: int = 0
    budget_min_paise: int | None = None
    budget_max_paise: int | None = None
    has_fit_profile: bool = False
    updated_at: datetime | None = None


class PersonalisationProfileUpdateIn(BaseModel):
    preferred_categories: list[str] | None = None
    preferred_colors: list[str] | None = None
    excluded_colors: list[str] | None = None
    preferred_styles: list[str] | None = None
    preferred_materials: list[str] | None = None
    preferred_fits: list[str] | None = None
    preferred_occasions: list[str] | None = None
    excluded_categories: list[str] | None = None
    excluded_product_ids: list[str] | None = None
    appearance_preferences: dict[str, str] | None = None
    preferred_units: Literal["cm", "in"] | None = None
    preferred_sizes: dict[str, str] | None = None
    budget_min_paise: int | None = Field(default=None, ge=0)
    budget_max_paise: int | None = Field(default=None, ge=0)


class PersonalisationConsentIn(BaseModel):
    personalisation_consent: bool | None = None
    behavioural_consent: bool | None = None
    policy_version: str = Field(default="2026-12", min_length=1, max_length=32)


class BehaviouralEventIn(BaseModel):
    event_type: EventTypeLiteral
    product_id: str | None = Field(default=None, max_length=64)
    category_slug: str | None = Field(default=None, max_length=80)
    search_query: str | None = Field(default=None, max_length=200)
    dedup_key: str | None = Field(default=None, max_length=120)


class BehaviouralEventOut(BaseModel):
    recorded: bool
    reason: str
    event_id: str | None = None


class PersonalisedProductOut(BaseModel):
    product_id: str
    slug: str
    name: str
    subtitle: str
    category_slug: str
    category_name: str
    price_paise: int
    currency: str = "INR"
    primary_image_path: str | None = None
    score: float
    explicit_reasons: list[str] = Field(default_factory=list)
    inferred_reasons: list[str] = Field(default_factory=list)
    explanation: str


class PersonalisedRecommendationsOut(BaseModel):
    is_personalised: bool
    is_cold_start: bool
    personalisation_consent: bool
    behavioural_consent: bool
    items: list[PersonalisedProductOut] = Field(default_factory=list)
