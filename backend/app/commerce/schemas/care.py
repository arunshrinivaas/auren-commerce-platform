"""Pydantic v2 schemas for Milestone 13.5 Post-Purchase Care Agent."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class CareOrderItemOut(BaseModel):
    order_item_id: str
    order_id: str
    order_number: str
    order_status: str
    ordered_at: datetime
    product_id: str | None = None
    product_slug: str | None = None
    product_name: str
    variant_label: str
    sku: str
    quantity: int
    primary_image_path: str | None = None


class CareOrderSummaryOut(BaseModel):
    order_id: str
    order_number: str
    status: str
    created_at: datetime
    items: list[CareOrderItemOut] = Field(default_factory=list)


class ProductCareOut(BaseModel):
    product_id: str
    product_slug: str
    product_name: str
    variant_label: str | None = None
    fabric_composition: str | None = None
    washing_method: str | None = None
    max_washing_temp: str | None = None
    bleaching_restrictions: str | None = None
    drying_method: str | None = None
    ironing_temperature: str | None = None
    dry_cleaning_instructions: str | None = None
    storage_recommendations: str | None = None
    special_care_warnings: list[str] = Field(default_factory=list)
    stain_treatment_guidance: str | None = None
    raw_fabric_and_care: str = ""
    source_reference: str
    verification_status: Literal[
        "MANUFACTURER_VERIFIED",
        "BRAND_VERIFIED",
        "CUSTOMER_SUPPLIED",
        "UNVERIFIED",
    ]
    has_verified_care: bool
    fallback_guidance: str


class CareAskIn(BaseModel):
    product_id: str | None = None
    order_item_id: str | None = None
    question: str = Field(..., min_length=2, max_length=600)


class CareAskOut(BaseModel):
    answer: str
    product_id: str
    product_slug: str
    product_name: str
    verification_status: str
    source_reference: str
    has_verified_care: bool
    care_details: ProductCareOut
    trace_id: str


class CareHistoryOut(BaseModel):
    id: str
    order_id: str | None = None
    order_item_id: str | None = None
    product_id: str | None = None
    product_slug: str
    product_name: str
    interaction_type: str
    question: str | None = None
    answer_summary: str | None = None
    verification_status: str
    source_reference: str
    trace_id: str | None = None
    created_at: datetime


class CareReminderCreateIn(BaseModel):
    product_id: str = Field(..., min_length=1, max_length=64)
    order_item_id: str | None = Field(default=None, max_length=64)
    title: str = Field(..., min_length=2, max_length=200)
    note: str | None = Field(default=None, max_length=600)
    scheduled_for: datetime
    timezone: str = Field(default="UTC", min_length=1, max_length=64)
    idempotency_key: str | None = Field(default=None, max_length=120)


class CareReminderUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    note: str | None = Field(default=None, max_length=600)
    scheduled_for: datetime | None = None
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    is_enabled: bool | None = None


class CareReminderOut(BaseModel):
    id: str
    order_id: str | None = None
    order_item_id: str | None = None
    product_id: str | None = None
    product_slug: str
    product_name: str
    title: str
    note: str | None = None
    scheduled_at_utc: datetime
    timezone: str
    is_enabled: bool
    delivery_status: str
    delivery_error: str | None = None
    created_at: datetime
    updated_at: datetime
