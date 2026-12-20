"""ORM models for AUREN Intelligence Core: execution traces, action proposals, approvals, and audit logs."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.commerce.database import CommerceBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class AgentExecutionTraceModel(CommerceBase):
    """Persisted execution trace for every AUREN Intelligence orchestrator task."""

    __tablename__ = "agent_execution_traces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    task_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    customer_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    agent_name: Mapped[str] = mapped_column(String(80), nullable=False)
    intent: Mapped[str] = mapped_column(String(80), nullable=False)
    autonomy_level: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tool_calls_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class AgentActionProposalModel(CommerceBase):
    """Level 2 / Level 3 action proposal bound to a canonical payload hash."""

    __tablename__ = "agent_action_proposals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    trace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("agent_execution_traces.id", ondelete="CASCADE"), nullable=False
    )
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action_type: Mapped[str] = mapped_column(String(64), nullable=False)
    autonomy_level: Mapped[int] = mapped_column(Integer, nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class AgentApprovalModel(CommerceBase):
    """Explicit customer approval/rejection bound to a proposal's payload hash."""

    __tablename__ = "agent_approvals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    proposal_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("agent_action_proposals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False
    )
    decision: Mapped[str] = mapped_column(String(24), nullable=False)
    bound_payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class AgentActionAuditLogModel(CommerceBase):
    """Immutable audit log of proposal lifecycle, approvals, invalidations, and executions."""

    __tablename__ = "agent_action_audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    proposal_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("agent_action_proposals.id", ondelete="SET NULL"), nullable=True, index=True
    )
    customer_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True
    )
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    details_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class StylistRecommendationModel(CommerceBase):
    """Persisted Personal Stylist recommendation session turn."""

    __tablename__ = "stylist_outfit_recommendations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    trace_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("agent_execution_traces.id", ondelete="SET NULL"), nullable=True
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    occasion: Mapped[str] = mapped_column(String(80), nullable=False)
    formality: Mapped[str] = mapped_column(String(64), nullable=False)
    budget_max_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clarification_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    outfits_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class StylistOutfitRecordModel(CommerceBase):
    """Individual generated outfit record addressable for save or alternatives."""

    __tablename__ = "stylist_outfit_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    recommendation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("stylist_outfit_recommendations.id", ondelete="CASCADE"), nullable=False
    )
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    occasion: Mapped[str] = mapped_column(String(80), nullable=False)
    outfit_json: Mapped[str] = mapped_column(Text, nullable=False)
    saved_wardrobe_outfit_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("wardrobe_outfits.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class OutfitVisualizationModel(CommerceBase):
    """Persisted AI Outfit Visualizer composition and private generated asset."""

    __tablename__ = "outfit_visualizations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    trace_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("agent_execution_traces.id", ondelete="SET NULL"), nullable=True
    )
    stylist_outfit_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("stylist_outfit_records.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    scene: Mapped[str] = mapped_column(String(80), nullable=False, default="Warm Stone Studio")
    visual_style: Mapped[str] = mapped_column(String(80), nullable=False, default="Editorial Minimal")
    product_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    wardrobe_item_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    resolved_items_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    provider_name: Mapped[str] = mapped_column(String(64), nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    generation_status: Mapped[str] = mapped_column(String(32), nullable=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    storage_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    is_saved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
