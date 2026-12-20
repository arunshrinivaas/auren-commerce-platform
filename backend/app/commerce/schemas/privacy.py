"""Pydantic v2 schemas for customer consent and encrypted measurement profiles."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ConsentTypeLiteral = Literal[
    "MEASUREMENT_STORAGE",
    "BESPOKE_PRODUCTION",
    "WARDROBE_STORAGE",
    "IMAGE_GENERATION",
    "CARE_REMINDERS",
    "PERSONALISATION",
    "BEHAVIOURAL_PERSONALISATION",
    "CAMERA_PROPORTION_CAPTURE",
]


class ConsentUpdateIn(BaseModel):
    consent_type: ConsentTypeLiteral
    granted: bool
    policy_version: str = Field(default="2026-01", min_length=1, max_length=32)


class ConsentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    consent_type: str
    granted: bool
    policy_version: str
    granted_at: datetime | None = None
    revoked_at: datetime | None = None
    updated_at: datetime


class ConsentAuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    consent_type: str
    action: str
    policy_version: str
    created_at: datetime


MeasurementSourceLiteral = Literal[
    "CUSTOMER_CONFIRMED",
    "CAMERA_ESTIMATED",
    "MANUAL_DRAFT",
]


class MeasurementProfileCreateIn(BaseModel):
    profile_label: str = Field(default="Primary", min_length=1, max_length=80)
    measurements: dict[str, float] = Field(..., min_length=1, max_length=20)
    source: MeasurementSourceLiteral = "CUSTOMER_CONFIRMED"
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    units: Literal["cm", "in"] = "cm"


class MeasurementProfileUpdateIn(BaseModel):
    profile_label: str | None = Field(default=None, min_length=1, max_length=80)
    measurements: dict[str, float] | None = Field(default=None, min_length=1, max_length=20)
    source: MeasurementSourceLiteral | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    units: Literal["cm", "in"] | None = None
    confirm_overwrite: bool = False


class MeasurementProfileOut(BaseModel):
    id: str
    profile_label: str
    measurements: dict[str, float]
    key_version: int
    payload_version: int
    measurement_version: int = 1
    source: MeasurementSourceLiteral = "CUSTOMER_CONFIRMED"
    is_validated: bool = True
    confidence: float = 1.0
    units: Literal["cm", "in"] = "cm"
    validated_at: datetime | None = None
    active_configuration_count: int = 0
    retention_expires_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
