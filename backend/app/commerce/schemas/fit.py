"""Pydantic v2 schemas for Fit & Size Guidance and deterministic recommendations."""

from typing import Literal

from pydantic import BaseModel, Field


class SizeChartRowOut(BaseModel):
    size: str
    in_stock: bool
    measurements: dict[str, list[float] | float]


class MeasurementInstructionOut(BaseModel):
    field: str
    label: str
    how_to_measure: str


class ReviewFitConsensusOut(BaseModel):
    sample_size: int = 0
    runs_small: int = 0
    true_to_size: int = 0
    runs_large: int = 0
    note: str = ""


class ProductFitGuideOut(BaseModel):
    product_id: str
    product_slug: str
    product_name: str
    department_slug: str
    category_slug: str
    is_coming_soon: bool
    fit_classification: Literal["SLIM", "REGULAR", "RELAXED", "OVERSIZED"]
    sizing_system: str
    available_sizes: list[str]
    in_stock_sizes: list[str]
    has_verified_garment_chart: bool
    body_chart: list[SizeChartRowOut]
    garment_chart: list[SizeChartRowOut]
    measurement_instructions: list[MeasurementInstructionOut]
    cut_and_fit_notes: str
    required_measurements: list[str]
    review_fit_consensus: ReviewFitConsensusOut


class FitRecommendationIn(BaseModel):
    chest_cm: float | None = Field(default=None, ge=60.0, le=180.0)
    waist_cm: float | None = Field(default=None, ge=50.0, le=170.0)
    hip_cm: float | None = Field(default=None, ge=65.0, le=180.0)
    shoulder_cm: float | None = Field(default=None, ge=30.0, le=75.0)
    sleeve_cm: float | None = Field(default=None, ge=45.0, le=90.0)
    inseam_cm: float | None = Field(default=None, ge=55.0, le=105.0)
    foot_length_cm: float | None = Field(default=None, ge=18.0, le=35.0)
    use_saved_profile: bool = False


class FitRecommendationOut(BaseModel):
    product_slug: str
    recommended_size: str | None = None
    alternative_size: str | None = None
    confidence: Literal["HIGH", "MEDIUM", "INSUFFICIENT_DATA"]
    explanation: str
    used_saved_profile: bool = False
    missing_measurements: list[str] = Field(default_factory=list)
    unavailable_ideal_size: str | None = None
