"""Pydantic v2 schemas for AUREN 18.3 Unified Customer Intelligence & Specialist Integration."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

FeedbackTypeLiteral = Literal[
    "USEFUL",
    "NOT_USEFUL",
    "FIT_CORRECT",
    "FIT_INCORRECT",
    "STYLE_MATCH",
    "STYLE_MISMATCH",
    "SAVED_OUTFIT",
    "PURCHASED",
    "REJECTED",
]


class ConsentStateSummaryOut(BaseModel):
    personalisation: bool
    measurement_storage: bool
    camera_proportion_capture: bool
    care_reminders: bool


class DerivedSignalOut(BaseModel):
    key: str
    value: str
    source: str
    confidence: float = Field(ge=0.0, le=1.0)
    updated_at: datetime
    explanation: str
    confirmed: bool = False


class ConfirmedProfileSummaryOut(BaseModel):
    preferred_categories: list[str] = Field(default_factory=list)
    preferred_colors: list[str] = Field(default_factory=list)
    excluded_colors: list[str] = Field(default_factory=list)
    preferred_styles: list[str] = Field(default_factory=list)
    preferred_materials: list[str] = Field(default_factory=list)
    preferred_fits: list[str] = Field(default_factory=list)
    preferred_occasions: list[str] = Field(default_factory=list)
    excluded_product_ids: list[str] = Field(default_factory=list)
    budget_min_paise: int | None = None
    budget_max_paise: int | None = None
    preferred_units: Literal["cm", "in"] = "cm"
    preferred_sizes: dict[str, str] = Field(default_factory=dict)


class MeasurementContextSummaryOut(BaseModel):
    """Non-PII measurement posture (never exposes raw cm/in values)."""

    has_profile: bool
    has_confirmed_measurements: bool
    provenance_source: Literal["CUSTOMER_CONFIRMED", "CAMERA_ESTIMATED", "MANUAL_DRAFT"] | None = None
    completeness_pct: int = 0


class OwnedWardrobeSummaryOut(BaseModel):
    total_items: int
    categories_owned: dict[str, int] = Field(default_factory=dict)
    owned_product_ids: list[str] = Field(default_factory=list)
    wardrobe_gaps: list[str] = Field(default_factory=list)


class PurchaseHistorySummaryOut(BaseModel):
    total_orders: int
    purchased_product_ids: list[str] = Field(default_factory=list)
    recent_purchased_items: list[str] = Field(default_factory=list)


class FeedbackSummaryOut(BaseModel):
    total_events: int
    useful_count: int
    not_useful_count: int
    fit_correct_count: int
    fit_incorrect_count: int
    rejected_product_ids: list[str] = Field(default_factory=list)


class UnifiedCustomerContextOut(BaseModel):
    customer_id: str
    assembled_at: datetime
    cache_hit: bool = False
    consents: ConsentStateSummaryOut
    confirmed_profile: ConfirmedProfileSummaryOut
    derived_signals: list[DerivedSignalOut] = Field(default_factory=list)
    measurement_status: MeasurementContextSummaryOut
    wardrobe: OwnedWardrobeSummaryOut
    purchases: PurchaseHistorySummaryOut
    wishlist_product_ids: list[str] = Field(default_factory=list)
    comparison_product_ids: list[str] = Field(default_factory=list)
    recently_viewed_product_ids: list[str] = Field(default_factory=list)
    feedback: FeedbackSummaryOut


class OccasionOutfitIn(BaseModel):
    occasion: str = Field(..., min_length=2, max_length=120)
    climate_or_context: str | None = Field(default=None, max_length=120)
    budget_max_paise: int | None = Field(default=None, ge=0)
    prefer_owned_wardrobe: bool = True
    use_llm_enhancement: bool = True


class OutfitSlotRecommendationOut(BaseModel):
    slot: str
    source: Literal["WARDROBE", "CATALOGUE"]
    item_id: str
    slug: str | None = None
    name: str
    category: str
    color: str | None = None
    price_paise: int | None = None
    is_purchasable: bool | None = None
    already_owned: bool = False
    rationale: str


class OccasionOutfitOut(BaseModel):
    trace_id: str
    occasion: str
    formality: str
    execution_mode: Literal["ADK_ENHANCED", "DETERMINISTIC_FALLBACK"]
    total_catalogue_cost_paise: int
    within_budget: bool
    budget_limit_paise: int | None = None
    slots: list[OutfitSlotRecommendationOut] = Field(default_factory=list)
    wardrobe_items_used: int
    catalogue_items_recommended: int
    excluded_reasons: list[str] = Field(default_factory=list)
    explanation: str
    latency_ms: int


class IntelligenceFeedbackIn(BaseModel):
    feedback_type: FeedbackTypeLiteral
    product_id: str | None = None
    category_slug: str | None = None
    target_style: str | None = Field(default=None, max_length=60)
    target_color: str | None = Field(default=None, max_length=60)
    note: str | None = Field(default=None, max_length=240)


class IntelligenceFeedbackOut(BaseModel):
    recorded: bool
    feedback_type: FeedbackTypeLiteral
    consent_applied: bool
    cache_invalidated: bool
    message: str
    context: UnifiedCustomerContextOut
