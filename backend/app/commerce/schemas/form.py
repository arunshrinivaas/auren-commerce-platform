"""Pydantic v2 schemas for Form configurations, Atelier Bespoke commissions, and Manufacturing."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class FormConfigurationCreateIn(BaseModel):
    product_slug: str = Field(..., min_length=1, max_length=140)
    pattern_id: str = Field(..., min_length=1, max_length=64)
    fabric_id: str = Field(..., min_length=1, max_length=64)
    option_ids: list[str] = Field(default_factory=list)
    measurement_profile_id: str | None = Field(default=None, max_length=64)
    commission_id: str | None = Field(default=None, max_length=64)


class FormConfigurationOut(BaseModel):
    id: str
    product_id: str
    base_pattern_id: str | None = None
    pattern_version: int | None = None
    fabric_id: str | None = None
    fabric_version: int | None = None
    measurement_profile_id: str | None = None
    measurement_version: int | None = None
    commission_id: str | None = None
    approval_id: str | None = None
    config_hash: str
    pricing_version: int
    price_breakdown: dict[str, Any]
    computed_unit_price_paise: int
    status: str
    created_at: datetime


class BespokeCommissionCreateIn(BaseModel):
    product_slug: str = Field(..., min_length=1, max_length=140)
    consultation_notes: str = Field(default="", max_length=2000)


class BespokeCommissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    commission_number: str
    customer_id: str
    product_id: str
    product_slug: str | None = None
    product_name: str | None = None
    assigned_atelier_id: str | None = None
    status: str
    consultation_scheduled_at: datetime | None = None
    consultation_notes: str
    bespoke_fee_paise: int
    created_at: datetime
    updated_at: datetime


class CustomerPatternRevisionOut(BaseModel):
    id: str
    commission_id: str
    revision_number: int
    pattern_notes: str
    status: str
    created_at: datetime


class CustomerApprovalOut(BaseModel):
    id: str
    pattern_revision_id: str
    approval_hash: str
    notes: str
    approved_at: datetime


class CommissionManufacturingSummaryOut(BaseModel):
    production_code: str
    status: str
    updated_at: datetime


class BespokeCommissionDetailOut(BespokeCommissionOut):
    revisions: list[CustomerPatternRevisionOut] = Field(default_factory=list)
    approvals: list[CustomerApprovalOut] = Field(default_factory=list)
    manufacturing_order: CommissionManufacturingSummaryOut | None = None


class RevisionRequestIn(BaseModel):
    notes: str = Field(..., min_length=1, max_length=2000)


class PatternRevisionCreateIn(BaseModel):
    pattern_notes: str = Field(..., min_length=1, max_length=2000)
    measurement_adjustments_ref: str = Field(default="", max_length=120)


class PatternRevisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    commission_id: str
    revision_number: int
    pattern_notes: str
    measurement_adjustments_ref: str
    status: str
    created_by_staff_id: str
    created_at: datetime


class PatternApprovalIn(BaseModel):
    pattern_revision_id: str = Field(..., min_length=1, max_length=64)
    notes: str = Field(default="", max_length=1000)


class ManufacturingStageUpdateIn(BaseModel):
    to_status: str = Field(..., min_length=1, max_length=40)
    reason: str = Field(default="", max_length=255)


class ManufacturingOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    production_code: str
    order_item_id: str
    commission_id: str | None = None
    fabric_id: str | None = None
    fabric_reserved_mm: int
    fabric_consumed: bool
    fulfillment_mode: str
    status: str
    assigned_atelier_id: str | None = None
    spec_snapshot: dict[str, Any]
    instructions_text: str
    created_at: datetime
    updated_at: datetime


class StaffAssignmentIn(BaseModel):
    staff_id: str = Field(..., min_length=1, max_length=64)
    reason: str = Field(default="", max_length=255)


class StaffGrantIn(BaseModel):
    staff_id: str = Field(..., min_length=1, max_length=64)
    expires_hours: int = Field(default=48, ge=1, le=720)


class ManufacturingStageLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    from_status: str | None = None
    to_status: str
    actor_id: str
    actor_role: str
    reason: str
    created_at: datetime


class AssignmentAuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    target_type: str
    target_id: str
    previous_staff_id: str | None = None
    new_staff_id: str | None = None
    admin_id: str
    reason: str
    created_at: datetime


class StaffCandidateOut(BaseModel):
    id: str
    first_name: str
    last_name: str
    email: str
    role: str


class AtelierManufacturingSummaryOut(BaseModel):
    id: str
    production_code: str
    order_number: str
    order_item_id: str
    product_name: str
    variant_label: str
    fulfillment_mode: str
    status: str
    previous_status: str | None = None
    assigned_atelier_id: str | None = None
    commission_id: str | None = None
    commission_number: str | None = None
    has_measurement_snapshot: bool
    created_at: datetime
    updated_at: datetime


class AtelierManufacturingDetailOut(ManufacturingOrderOut):
    order_number: str
    product_name: str
    variant_label: str
    commission_number: str | None = None
    approved_revision_number: int | None = None
    has_measurement_snapshot: bool
    has_active_measurement_grant: bool
    stage_logs: list[ManufacturingStageLogOut] = Field(default_factory=list)
    assignment_logs: list[AssignmentAuditLogOut] = Field(default_factory=list)
    staff_candidates: list[StaffCandidateOut] = Field(default_factory=list)


class InternalNoteIn(BaseModel):
    note: str = Field(..., min_length=1, max_length=1000)
