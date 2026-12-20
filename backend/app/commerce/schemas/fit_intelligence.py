"""Pydantic v2 schemas for AUREN Fit Intelligence + Premium Custom Fit (Milestone 13.4)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class FitIntelligenceRecommendIn(BaseModel):
    product_id: str | None = None
    product_slug: str | None = None
    fit_preference: Literal["SLIM", "REGULAR", "RELAXED"] = "REGULAR"
    use_saved_profile: bool = True
    chest_cm: float | None = Field(default=None, ge=60.0, le=180.0)
    waist_cm: float | None = Field(default=None, ge=50.0, le=170.0)
    hip_cm: float | None = Field(default=None, ge=65.0, le=180.0)
    shoulder_cm: float | None = Field(default=None, ge=30.0, le=75.0)
    sleeve_cm: float | None = Field(default=None, ge=45.0, le=90.0)
    inseam_cm: float | None = Field(default=None, ge=55.0, le=105.0)
    foot_length_cm: float | None = Field(default=None, ge=18.0, le=35.0)


class FitIntelligenceRecommendOut(BaseModel):
    product_id: str
    product_slug: str
    product_name: str
    category_name: str
    recommended_size: str | None = None
    variant_available: bool = False
    fit_preference: str
    fit_confidence: Literal["HIGH", "MEDIUM", "INSUFFICIENT_DATA"]
    explanation: str
    alternative_size: str | None = None
    fit_warnings: list[str] = Field(default_factory=list)
    custom_fit_eligible: bool = False
    measurement_profile_status: Literal[
        "ACTIVE_CONSENTED", "NO_PROFILE", "CONSENT_REQUIRED"
    ]
    used_saved_profile: bool = False
    trace_id: str | None = None


class FitProfileStatusOut(BaseModel):
    has_active_profile: bool
    profile_count: int
    measurement_storage_consent: bool
    status: Literal["ACTIVE_CONSENTED", "NO_PROFILE", "CONSENT_REQUIRED"]
    last_updated_at: datetime | None = None


class CustomFitEligibilityOut(BaseModel):
    product_id: str
    product_slug: str
    product_name: str
    custom_fit_eligible: bool
    fulfillment_mode: str
    reason: str
    form_options: dict[str, Any] | None = None


class CustomConfigCreateIn(BaseModel):
    product_slug: str
    base_pattern_id: str
    fabric_id: str
    fit_preference: str = "REGULAR"
    selected_option_ids: list[str] = Field(default_factory=list)
    measurement_profile_id: str | None = None
    monogram_text: str | None = None
    notes: str | None = None
    confirm_configuration: bool = False


class CustomConfigOut(BaseModel):
    id: str
    product_id: str
    product_slug: str
    product_name: str
    status: str
    computed_unit_price_paise: int
    currency: str = "INR"
    selected_options: dict[str, Any]
    price_breakdown: dict[str, Any]
    created_at: datetime
