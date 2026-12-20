"""Transactional outbox ORM model for AUREN -> RECON event publishing."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.commerce.database import CommerceBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class CommerceOutboxEvent(CommerceBase):
    """Transactional outbox event written atomically with AUREN commerce mutations."""

    __tablename__ = "commerce_outbox_events"
    __table_args__ = (
        Index("ix_commerce_outbox_status_created", "status", "created_at"),
        Index("ix_commerce_outbox_merchant_ref", "merchant_reference"),
    )

    event_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    event_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1.0")
    aggregate_type: Mapped[str] = mapped_column(String(64), nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    merchant_reference: Mapped[str] = mapped_column(String(64), nullable=False)
    correlation_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    claimed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    claimed_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PENDING", index=True
    )


class InternalRecoveryRecord(CommerceBase):
    """Idempotency and audit record for RECON-authorized internal recovery commands."""

    __tablename__ = "internal_recovery_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    operation_type: Mapped[str] = mapped_column(String(64), nullable=False)
    merchant_reference: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    external_request_id: Mapped[str] = mapped_column(String(128), nullable=False)
    requested_by_service: Mapped[str] = mapped_column(String(32), nullable=False, default="RECON")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="COMPLETED")
    response_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
