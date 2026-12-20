"""Transactional outbox & background Kafka publisher for AUREN -> RECON integration."""

from __future__ import annotations

import asyncio
import json
import logging
import random
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from aiokafka import AIOKafkaProducer
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import AsyncSessionLocal
from app.commerce.models.outbox import CommerceOutboxEvent
from app.core.config import get_settings

logger = logging.getLogger("auren.commerce.outbox")

SUPPORTED_EVENT_TYPES = frozenset(
    {
        "payment.initiated",
        "payment.pending",
        "payment.succeeded",
        "payment.failed",
        "order.created",
        "order.creation_failed",
        "order.cancelled",
        "inventory.reserved",
        "inventory.reservation_failed",
        "inventory.released",
        "shipment.creation_failed",
        "shipment.retried",
    }
)

CANONICAL_EVENT_VERSION = "1.0"

ALLOWED_METADATA_KEYS = frozenset(
    {
        "payment_method",
        "payment_gateway",
        "demo_fault",
        "duplicate_delivery",
        "reconstructed_by",
        "requested_by_service",
        "external_request_id",
        "idempotency_key",
        "variant_id",
        "sku",
        "quantity",
        "released_quantity",
        "items",
        "subtotal_paise",
        "shipping_paise",
        "tax_paise",
        "shipping_method",
        "fulfillment_mode",
        "attempt_number",
    }
)

_DEFAULT_STATUS_BY_EVENT_TYPE = {
    "payment.initiated": "INITIATED",
    "payment.pending": "PENDING",
    "payment.succeeded": "SUCCEEDED",
    "payment.failed": "FAILED",
    "order.created": "CREATED",
    "order.creation_failed": "FAILED",
    "order.cancelled": "CANCELLED",
    "inventory.reserved": "RESERVED",
    "inventory.reservation_failed": "FAILED",
    "inventory.released": "RELEASED",
    "shipment.creation_failed": "FAILED",
    "shipment.retried": "RETRIED",
}


def route_recon_topic(event_type: str) -> str:
    """Route AUREN domain events to RECON's existing Kafka topics."""
    if event_type.startswith("payment."):
        return "recon.transactions.events"
    return "recon.orders.events"


def sanitize_metadata(raw_metadata: dict | None) -> dict:
    """Return a strictly allowlisted metadata dict with zero customer PII."""
    if not isinstance(raw_metadata, dict):
        return {}
    return {k: v for k, v in raw_metadata.items() if k in ALLOWED_METADATA_KEYS}


def validate_canonical_envelope(envelope: dict) -> dict:
    """Validate required canonical AUREN -> RECON envelope fields."""
    required_str = (
        "event_id",
        "event_version",
        "event_type",
        "occurred_at",
        "producer",
        "merchant_reference",
        "correlation_id",
        "currency",
        "status",
    )
    for field in required_str:
        val = envelope.get(field)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"Canonical envelope missing required field '{field}'.")
    if envelope["event_type"] not in SUPPORTED_EVENT_TYPES:
        raise ValueError(f"Unsupported canonical event_type '{envelope['event_type']}'.")
    if envelope["currency"].upper() != "INR":
        raise ValueError(f"Unsupported currency '{envelope['currency']}'; expected INR.")
    amount = envelope.get("amount_paise")
    if amount is not None and (not isinstance(amount, int) or isinstance(amount, bool) or amount < 0):
        raise ValueError("Canonical envelope 'amount_paise' must be a non-negative integer when provided.")
    return envelope


def build_recon_envelope(row: CommerceOutboxEvent) -> dict:
    """Build RECON-compatible canonical event envelope from a CommerceOutboxEvent row."""
    payload = json.loads(row.payload) if row.payload else {}
    payment_ref = payload.get("payment_reference") or payload.get("provider_transaction_id")
    order_id = payload.get("order_id") or (row.aggregate_id if row.aggregate_type == "order" else None)
    status_val = (
        payload.get("status")
        or payload.get("order_status")
        or _DEFAULT_STATUS_BY_EVENT_TYPE.get(row.event_type, "UNKNOWN")
    )
    raw_meta = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else payload
    metadata = sanitize_metadata(raw_meta)
    amount_paise = payload.get("amount_paise")
    if amount_paise is not None:
        amount_paise = int(amount_paise)

    envelope = {
        "event_id": row.event_id,
        "schema_version": row.event_version,
        "event_version": row.event_version,
        "event_type": row.event_type,
        "occurred_at": row.created_at.isoformat(),
        "producer": "AUREN",
        "aggregate_type": row.aggregate_type,
        "aggregate_id": row.aggregate_id,
        "transaction_id": payment_ref,
        "payment_reference": payment_ref,
        "order_id": order_id,
        "merchant_reference": row.merchant_reference,
        "correlation_id": row.correlation_id,
        "amount_paise": amount_paise,
        "currency": str(payload.get("currency", "INR")).upper(),
        "status": str(status_val),
        "failure_code": payload.get("failure_code"),
        "failure_reason": payload.get("failure_reason") or payload.get("error"),
        "metadata": metadata,
        "payload": payload,
    }
    return envelope


def enqueue_outbox_event(
    session: AsyncSession,
    *,
    event_type: str,
    aggregate_type: str,
    aggregate_id: str,
    merchant_reference: str,
    correlation_id: str,
    payload_data: dict,
    event_id: str | None = None,
) -> CommerceOutboxEvent:
    """Stage a CommerceOutboxEvent in the active DB transaction (caller commits)."""
    if event_type not in SUPPORTED_EVENT_TYPES:
        raise ValueError(f"Unsupported outbox event_type: {event_type}")

    # Convert paise to INR decimal string when amount_paise is present
    enriched = dict(payload_data)
    enriched.setdefault("source_system", "AUREN")
    enriched.setdefault("currency", "INR")
    if "amount_paise" in enriched and enriched["amount_paise"] is not None:
        paise = int(enriched["amount_paise"])
        enriched.setdefault("amount", f"{Decimal(paise) / Decimal(100):.2f}")

    row = CommerceOutboxEvent(
        event_id=event_id or str(uuid.uuid4()),
        event_type=event_type,
        event_version="1.0",
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        merchant_reference=merchant_reference,
        correlation_id=correlation_id,
        payload=json.dumps(enriched),
        status="PENDING",
        created_at=datetime.now(timezone.utc),
    )
    session.add(row)
    return row


class AurenKafkaOutboxPublisher:
    """Background async publisher draining commerce_outbox_events to Apache Kafka."""

    def __init__(
        self,
        *,
        bootstrap_servers: str | None = None,
        client_id: str | None = None,
        publish_timeout: float | None = None,
        retry_limit: int | None = None,
        poll_interval_seconds: float = 1.0,
        worker_id: str = "auren-outbox-pub-1",
    ):
        cfg = get_settings()
        self.bootstrap_servers = bootstrap_servers or cfg.recon_kafka_bootstrap_servers
        self.client_id = client_id or cfg.recon_kafka_client_id
        self.publish_timeout = publish_timeout or cfg.recon_kafka_publish_timeout
        self.retry_limit = retry_limit or cfg.recon_kafka_retry_limit
        self.poll_interval = poll_interval_seconds
        self.worker_id = worker_id

        self._producer: AIOKafkaProducer | None = None
        self._running = False
        self._task: asyncio.Task | None = None
        self.kafka_connected = False
        self.published_count = 0
        self.failed_count = 0

    @property
    def status(self) -> str:
        return "RUNNING" if (self._running and self._task and not self._task.done()) else "STOPPED"

    async def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        self._producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            client_id=self.client_id,
            acks="all",
            enable_idempotence=True,
        )
        await asyncio.wait_for(self._producer.start(), timeout=self.publish_timeout)
        self.kafka_connected = True
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("AurenKafkaOutboxPublisher started (bootstrap=%s)", self.bootstrap_servers)

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

        try:
            async with AsyncSessionLocal() as db:
                await db.execute(
                    update(CommerceOutboxEvent)
                    .where(
                        CommerceOutboxEvent.status == "CLAIMED",
                        CommerceOutboxEvent.claimed_by == self.worker_id,
                    )
                    .values(status="PENDING", claimed_by=None, claimed_at=None)
                )
                await db.commit()
        except Exception:
            logger.exception("Failed releasing claimed outbox rows on shutdown")

        if self._producer:
            try:
                await self._producer.stop()
            finally:
                self._producer = None
                self.kafka_connected = False
        logger.info("AurenKafkaOutboxPublisher stopped.")

    async def _run_loop(self) -> None:
        while self._running:
            try:
                await self.publish_pending_batch()
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Error in AUREN outbox publisher loop")
            await asyncio.sleep(self.poll_interval)

    async def _claim_pending(self, limit: int = 50, stale_seconds: int = 60) -> list[CommerceOutboxEvent]:
        now = datetime.now(timezone.utc)
        stale_cutoff = now - timedelta(seconds=stale_seconds)
        async with AsyncSessionLocal() as db:
            is_pg = db.bind is not None and db.bind.dialect.name == "postgresql"
            stmt = (
                select(CommerceOutboxEvent)
                .where(
                    (CommerceOutboxEvent.status == "PENDING")
                    | (
                        (CommerceOutboxEvent.status == "CLAIMED")
                        & (CommerceOutboxEvent.claimed_at < stale_cutoff)
                    )
                )
                .order_by(CommerceOutboxEvent.created_at.asc())
                .limit(limit)
            )
            if is_pg:
                stmt = stmt.with_for_update(skip_locked=True)
            rows = list((await db.scalars(stmt)).all())
            for r in rows:
                r.status = "CLAIMED"
                r.claimed_by = self.worker_id
                r.claimed_at = now
            await db.commit()
            return rows

    async def publish_pending_batch(self, limit: int = 50) -> int:
        if not self._producer:
            return 0
        claimed = await self._claim_pending(limit=limit)
        published = 0
        for row in claimed:
            topic = route_recon_topic(row.event_type)
            envelope = build_recon_envelope(row)
            key = (row.merchant_reference or row.correlation_id or row.event_id).encode("utf-8")
            value = json.dumps(envelope).encode("utf-8")

            last_err = ""
            acked = False
            for attempt in range(max(1, self.retry_limit - row.retry_count)):
                try:
                    await asyncio.wait_for(
                        self._producer.send_and_wait(topic, value=value, key=key),
                        timeout=self.publish_timeout,
                    )
                    acked = True
                    break
                except Exception as exc:
                    last_err = str(exc) or exc.__class__.__name__
                    self.kafka_connected = False
                    if attempt + 1 < max(1, self.retry_limit - row.retry_count):
                        await asyncio.sleep(0.05 * (2**attempt) + random.uniform(0, 0.03))

            async with AsyncSessionLocal() as db:
                db_row = await db.get(CommerceOutboxEvent, row.event_id)
                if not db_row:
                    continue
                if acked:
                    self.kafka_connected = True
                    db_row.status = "PUBLISHED"
                    db_row.published_at = datetime.now(timezone.utc)
                    db_row.last_error = None
                    published += 1
                    self.published_count += 1
                else:
                    db_row.retry_count += 1
                    db_row.last_error = last_err
                    if db_row.retry_count >= self.retry_limit:
                        db_row.status = "FAILED"
                        self.failed_count += 1
                    else:
                        db_row.status = "PENDING"
                        db_row.claimed_by = None
                        db_row.claimed_at = None
                await db.commit()
        return published


auren_outbox_publisher = AurenKafkaOutboxPublisher()
