"""Pydantic v2 schemas for AUREN 18.2 3D Virtual Try-On & Garment Visualisation."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

BodyProportionField = Literal[
    "height_cm",
    "shoulder_cm",
    "chest_cm",
    "waist_cm",
    "hip_cm",
    "inseam_cm",
    "arm_length_cm",
]

GarmentArchetype = Literal[
    "TOPS_SHIRT",
    "TOPS_TEE",
    "TOPS_KNITWEAR",
    "OUTERWEAR",
    "TROUSERS",
    "DENIM",
    "FOOTWEAR_LOW",
    "FOOTWEAR_BOOT",
    "UNDERWEAR_TOP",
    "UNDERWEAR_BOTTOM",
    "ACCESSORIES_BELT",
    "UNSUPPORTED_3D",
]


class BodyMeasurementProvenanceOut(BaseModel):
    profile_id: str | None = None
    source: Literal["CUSTOMER_CONFIRMED", "CAMERA_ESTIMATED", "MANUAL_DRAFT"] | None = None
    is_validated: bool = False
    confidence: float | None = None
    units: Literal["cm", "in"] = "cm"
    validated_at: datetime | None = None
    updated_at: datetime | None = None


class BodyProportionsOut(BaseModel):
    """Customer-specific 3D body dimensions (cm). Missing fields remain null; never invented."""

    height_cm: float | None = None
    shoulder_cm: float | None = None
    chest_cm: float | None = None
    waist_cm: float | None = None
    hip_cm: float | None = None
    inseam_cm: float | None = None
    arm_length_cm: float | None = None


class AppearanceProfileOut(BaseModel):
    """Non-sensitive visible Digital Human appearance settings (never infers identity)."""

    complexion_hex: str = "#C89D7C"
    complexion_label: str = "Warm Sand"
    hair_style: Literal["SHORT_TAPER", "TEXTURED_CROP", "SIDE_PART", "BUZZ", "LONG_SWEPT"] = "SHORT_TAPER"
    hair_hex: str = "#262320"
    source: Literal["CUSTOMER_CONFIRMED", "CAMERA_ESTIMATED", "DEFAULT"] = "DEFAULT"
    is_confirmed: bool = False


class AppearanceUpdateIn(BaseModel):
    complexion_hex: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    complexion_label: str = Field(..., min_length=2, max_length=60)
    hair_style: Literal["SHORT_TAPER", "TEXTURED_CROP", "SIDE_PART", "BUZZ", "LONG_SWEPT"] = "SHORT_TAPER"
    hair_hex: str = Field(default="#262320", pattern=r"^#[0-9A-Fa-f]{6}$")
    confirm: bool = True


class VideoCalibrationIn(BaseModel):
    """Guided video (or photo fallback) proportion & visible appearance extraction."""

    height_cm: float = Field(..., ge=120.0, le=230.0)
    capture_mode: Literal["GUIDED_VIDEO", "PHOTO_FALLBACK"] = "GUIDED_VIDEO"
    angles_captured: list[
        Literal["FRONT", "SIDE", "LEFT_SIDE", "RIGHT_SIDE", "REAR", "TURNAROUND_360"]
    ] = Field(default_factory=lambda: ["FRONT", "LEFT_SIDE", "RIGHT_SIDE", "REAR"])
    lighting_score: float = Field(default=0.82, ge=0.0, le=1.0)
    framing_score: float = Field(default=0.85, ge=0.0, le=1.0)
    visibility_ok: bool = True
    shoulder_cm: float | None = Field(default=None, ge=30.0, le=65.0)
    chest_cm: float | None = Field(default=None, ge=65.0, le=155.0)
    waist_cm: float | None = Field(default=None, ge=50.0, le=150.0)
    hip_cm: float | None = Field(default=None, ge=70.0, le=160.0)
    inseam_cm: float | None = Field(default=None, ge=55.0, le=105.0)
    arm_length_cm: float | None = Field(default=None, ge=45.0, le=85.0)
    estimated_complexion_hex: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    estimated_complexion_label: str | None = Field(default=None, max_length=60)
    confidence: float = Field(default=0.78, ge=0.1, le=1.0)
    confirm_overwrite: bool = False


class MeasurementConfidenceDetailOut(BaseModel):
    """Per-measurement confidence, provenance, and auto-sizing eligibility."""

    field: BodyProportionField
    value: float | None = None
    unit: Literal["cm", "in"] = "cm"
    confidence: float = Field(ge=0.0, le=1.0)
    source: Literal["CUSTOMER_CONFIRMED", "CAMERA_ESTIMATED", "MANUAL_DRAFT"] | None = None
    is_validated: bool = False
    updated_at: datetime | None = None
    eligible_for_auto_sizing: bool = False
    exclusion_reason: str | None = None


class VideoFrameIn(BaseModel):
    angle: Literal["FRONT", "SIDE", "LEFT_SIDE", "RIGHT_SIDE", "REAR", "TURNAROUND_360"] = "FRONT"
    image_b64: str = Field(..., min_length=32)


class ReconstructFromVideoIn(BaseModel):
    """Live MediaPipe + Meta MHR multi-view reconstruction request."""

    height_cm: float = Field(..., ge=120.0, le=230.0)
    frames: list[VideoFrameIn] = Field(..., min_length=1, max_length=12)
    confirm_overwrite: bool = False


class BodyModelResponseOut(BaseModel):
    measurement_storage_consent: bool
    camera_proportion_consent: bool
    has_profile: bool
    has_confirmed_measurements: bool
    completeness_pct: int = Field(ge=0, le=100)
    available_fields: list[BodyProportionField] = Field(default_factory=list)
    missing_fields: list[BodyProportionField] = Field(default_factory=list)
    proportions: BodyProportionsOut
    measurement_details: list[MeasurementConfidenceDetailOut] = Field(default_factory=list)
    reconstructed_glb_url: str | None = None
    reconstruction_quality: dict | None = None
    provenance: BodyMeasurementProvenanceOut
    privacy_notice: str


class CameraEstimateIn(BaseModel):
    """Proportions derived locally in-browser from camera pose keypoints."""

    height_cm: float | None = Field(default=None, ge=120.0, le=230.0)
    shoulder_cm: float | None = Field(default=None, ge=30.0, le=65.0)
    chest_cm: float | None = Field(default=None, ge=65.0, le=155.0)
    waist_cm: float | None = Field(default=None, ge=50.0, le=150.0)
    hip_cm: float | None = Field(default=None, ge=70.0, le=160.0)
    inseam_cm: float | None = Field(default=None, ge=55.0, le=105.0)
    arm_length_cm: float | None = Field(default=None, ge=45.0, le=85.0)
    confidence: float = Field(default=0.72, ge=0.1, le=1.0)
    confirm_overwrite: bool = False


class ConfirmMeasurementsIn(BaseModel):
    """Promote camera-estimated or draft measurements to CUSTOMER_CONFIRMED."""

    profile_id: str | None = None
    height_cm: float | None = Field(default=None, ge=120.0, le=230.0)
    shoulder_cm: float | None = Field(default=None, ge=30.0, le=65.0)
    chest_cm: float | None = Field(default=None, ge=65.0, le=155.0)
    waist_cm: float | None = Field(default=None, ge=50.0, le=150.0)
    hip_cm: float | None = Field(default=None, ge=70.0, le=160.0)
    inseam_cm: float | None = Field(default=None, ge=55.0, le=105.0)
    arm_length_cm: float | None = Field(default=None, ge=45.0, le=85.0)


class TryOnSessionIn(BaseModel):
    product_id: str | None = None
    product_slug: str | None = None
    color_name: str | None = None
    size: str | None = None


class TryOnColorwayOut(BaseModel):
    name: str
    hex: str | None = None
    image_url: str | None = None
    in_stock: bool = False


class TryOnSizeOptionOut(BaseModel):
    size: str
    in_stock: bool
    stock_quantity: int
    is_purchasable: bool


class TryOnFitZoneOut(BaseModel):
    zone: Literal["chest", "shoulders", "waist", "hips", "length", "footwear"]
    label: str
    status: Literal["OPTIMAL", "SNUG", "RELAXED", "TIGHT", "LOOSE", "UNVERIFIED"]
    delta_cm: float | None = None
    note: str


class TryOnSessionOut(BaseModel):
    product_id: str
    product_slug: str
    product_name: str
    department: str
    category: str
    price_paise: int
    is_enquiry_only: bool
    is_purchasable: bool
    supports_3d: bool
    archetype: GarmentArchetype
    fit_classification: str
    geometry_fidelity: Literal["PROPORTIONAL_SHELL", "UNSUPPORTED_2D_ONLY"]
    limitation_note: str
    selected_color: str | None = None
    selected_color_hex: str | None = None
    selected_size: str | None = None
    selected_variant_id: str | None = None
    garment_texture_url: str | None = None
    garment_glb_url: str | None = None
    appearance: AppearanceProfileOut = Field(default_factory=AppearanceProfileOut)
    available_colors: list[TryOnColorwayOut] = Field(default_factory=list)
    size_options: list[TryOnSizeOptionOut] = Field(default_factory=list)
    suggested_size: str | None = None
    alternative_sizes: list[str] = Field(default_factory=list)
    recommendation_confidence: Literal["HIGH", "MEDIUM", "LOW"] | None = None
    recommendation_explanation: str
    deterministic_vs_visual_note: str
    tight_areas: list[str] = Field(default_factory=list)
    loose_areas: list[str] = Field(default_factory=list)
    fit_zones: list[TryOnFitZoneOut] = Field(default_factory=list)
    body_model: BodyModelResponseOut


class TryOnSaveIn(BaseModel):
    product_id: str
    color_name: str | None = None
    size: str | None = None
    title: str | None = Field(default=None, max_length=160)
    notes: str | None = Field(default=None, max_length=240)
    idempotency_key: str | None = Field(default=None, max_length=128)


class TryOnSavedItemOut(BaseModel):
    id: str
    customer_id: str
    title: str
    product_id: str | None = None
    product_slug: str | None = None
    product_name: str
    color_name: str | None = None
    size: str | None = None
    archetype: str | None = None
    suggested_size: str | None = None
    provenance_source: str | None = None
    image_url: str | None = None
    is_purchasable: bool | None = None
    disclosure: str
    created_at: datetime
