"""Phase 3 Form, Bespoke Commission, Pattern Approval, and Manufacturing ORM models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.commerce.database import CommerceBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class FormBasePattern(CommerceBase):
    """Reusable, versioned garment base pattern."""

    __tablename__ = "form_base_patterns"
    __table_args__ = (
        CheckConstraint("fabric_consumption_mm > 0", name="ck_pattern_consumption_positive"),
        UniqueConstraint("pattern_code", "pattern_version", name="uq_pattern_code_version"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    pattern_code: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    pattern_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    garment_type: Mapped[str] = mapped_column(String(60), nullable=False)
    measurement_schema_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    fabric_consumption_mm: Mapped[int] = mapped_column(Integer, nullable=False, default=1500)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ProductPatternBinding(CommerceBase):
    """Versioned many-to-many binding between Products and reusable FormBasePatterns."""

    __tablename__ = "product_pattern_bindings"
    __table_args__ = (
        UniqueConstraint(
            "product_id", "pattern_id", "pattern_version", name="uq_product_pattern_ver"
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pattern_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("form_base_patterns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pattern_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class FormFabricMaterial(CommerceBase):
    """Fabric and material catalogue with integer millimetre hard inventory."""

    __tablename__ = "form_fabrics"
    __table_args__ = (
        CheckConstraint("surcharge_paise >= 0", name="ck_form_fabrics_surcharge_non_negative"),
        CheckConstraint("available_meters_mm >= 0", name="ck_form_fabrics_avail_non_negative"),
        CheckConstraint("reserved_meters_mm >= 0", name="ck_form_fabrics_res_non_negative"),
        UniqueConstraint("material_code", "fabric_version", name="uq_fabric_code_version"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    material_code: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    fabric_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    composition: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    gsm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    surcharge_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    required_membership_tier: Mapped[str] = mapped_column(String(32), nullable=False, default="STANDARD")
    available_meters_mm: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reserved_meters_mm: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class BespokeOptionGroup(CommerceBase):
    """Option group (FIT, CONSTRUCTION, FINISHING, PERSONALISATION) for a product."""

    __tablename__ = "bespoke_option_groups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    group_code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    options: Mapped[list["BespokeOption"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )


class BespokeOption(CommerceBase):
    """Individual configurable option with compatibility and membership rules."""

    __tablename__ = "bespoke_options"
    __table_args__ = (
        CheckConstraint("surcharge_paise >= 0", name="ck_bespoke_options_surcharge_non_negative"),
        UniqueConstraint("group_id", "option_code", "option_version", name="uq_option_code_ver"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    group_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bespoke_option_groups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    option_code: Mapped[str] = mapped_column(String(60), nullable=False)
    option_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    label: Mapped[str] = mapped_column(String(160), nullable=False)
    charge_category: Mapped[str] = mapped_column(String(40), nullable=False, default="CONSTRUCTION")
    surcharge_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    required_membership_tier: Mapped[str] = mapped_column(String(32), nullable=False, default="STANDARD")
    compatible_pattern_codes_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    incompatible_option_codes_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    group: Mapped["BespokeOptionGroup"] = relationship(back_populates="options")


class BespokeCommission(CommerceBase):
    """Atelier Bespoke pre-checkout consultation, pattern development, and approval record."""

    __tablename__ = "bespoke_commissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    commission_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    assigned_atelier_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="REQUESTED", index=True)
    consultation_scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    consultation_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    bespoke_fee_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class PatternRevision(CommerceBase):
    """Individually developed bespoke pattern revision awaiting client approval."""

    __tablename__ = "pattern_revisions"
    __table_args__ = (
        UniqueConstraint("commission_id", "revision_number", name="uq_commission_revision_num"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    commission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bespoke_commissions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    pattern_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    measurement_adjustments_ref: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="AWAITING_CLIENT_APPROVAL")
    created_by_staff_id: Mapped[str] = mapped_column(String(36), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class CustomerApproval(CommerceBase):
    """Immutable customer sign-off for a bespoke PatternRevision."""

    __tablename__ = "customer_approvals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    commission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bespoke_commissions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pattern_revision_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pattern_revisions.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False
    )
    approval_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ManufacturingOrder(CommerceBase):
    """Opaque-reference manufacturing order decoupled from customer PII."""

    __tablename__ = "manufacturing_orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    production_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    order_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("order_items.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    commission_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("bespoke_commissions.id", ondelete="SET NULL"), nullable=True
    )
    fabric_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("form_fabrics.id", ondelete="SET NULL"), nullable=True
    )
    fabric_reserved_mm: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    fabric_consumed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fulfillment_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="ORDER_ACCEPTED", index=True)
    previous_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    assigned_atelier_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    spec_snapshot_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    instructions_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class ManufacturingStageLog(CommerceBase):
    """Immutable audit log of manufacturing stage transitions."""

    __tablename__ = "manufacturing_stage_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    manufacturing_order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("manufacturing_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class OrderMeasurementSnapshot(CommerceBase):
    """Order-scoped AES-256-GCM encrypted production measurement snapshot."""

    __tablename__ = "order_measurement_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    order_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("order_items.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    production_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    encrypted_payload: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    key_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    payload_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    retention_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class StaffMeasurementGrant(CommerceBase):
    """Time-boxed, assignment-bound staff permission to read an order measurement snapshot."""

    __tablename__ = "staff_measurement_grants"
    __table_args__ = (
        Index("ix_staff_grants_staff_mfg", "staff_id", "manufacturing_order_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    manufacturing_order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("manufacturing_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    staff_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    granted_by_admin_id: Mapped[str] = mapped_column(String(36), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class AssignmentAuditLog(CommerceBase):
    """Immutable audit trail of admin staff assignments to commissions/manufacturing orders."""

    __tablename__ = "assignment_audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    target_type: Mapped[str] = mapped_column(String(40), nullable=False)
    target_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    previous_staff_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    new_staff_id: Mapped[str] = mapped_column(String(36), nullable=False)
    admin_id: Mapped[str] = mapped_column(String(36), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
