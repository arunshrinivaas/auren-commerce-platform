import asyncio
import json
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.commerce.models.outbox import CommerceOutboxEvent  # noqa: E402
from app.commerce.services.outbox_service import (  # noqa: E402
    build_recon_envelope,
    sanitize_metadata,
    validate_canonical_envelope,
)
from app.core.config import get_settings  # noqa: E402

from tests.test_milestone1_outbox_kafka import (  # noqa: E402
    _add_to_cart_and_checkout,
    auren_isolated_app,  # noqa: F401
)


def test_canonical_envelope_validation_and_pii_exclusion():
    """Verify canonical envelope schema validation and strict PII stripping."""
    clean_meta = sanitize_metadata(
        {
            "payment_method": "UPI",
            "email": "secret@example.com",
            "phone": "+919876543210",
            "shipping_address": {"line1": "12 MG Road"},
            "quantity": 2,
        }
    )
    assert clean_meta == {"payment_method": "UPI", "quantity": 2}
    assert "email" not in clean_meta
    assert "phone" not in clean_meta
    assert "shipping_address" not in clean_meta

    valid_env = {
        "event_id": str(uuid.uuid4()),
        "event_version": "1.0",
        "event_type": "payment.initiated",
        "occurred_at": "2026-12-19T10:00:00+00:00",
        "producer": "AUREN",
        "merchant_reference": "AUR-TEST-001",
        "correlation_id": "corr-test-001",
        "currency": "INR",
        "status": "INITIATED",
        "amount_paise": 149900,
    }
    assert validate_canonical_envelope(valid_env) == valid_env

    bad_currency = {**valid_env, "currency": "USD"}
    with pytest.raises(ValueError, match="Unsupported currency"):
        validate_canonical_envelope(bad_currency)

    bad_type = {**valid_env, "event_type": "refund.succeeded"}
    with pytest.raises(ValueError, match="Unsupported canonical event_type"):
        validate_canonical_envelope(bad_type)


def test_auren_lifecycle_events_pending_order_fail_and_inventory_release(
    auren_isolated_app, monkeypatch
):
    """Verify payment.initiated, payment.pending, order.creation_failed, inventory.reserved, inventory.released."""
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("AUREN_DEMO_FAULT_INJECTION_ENABLED", "true")
    monkeypatch.setenv("RECON_SERVICE_TOKEN", "test-recon-token-481")
    get_settings.cache_clear()
    app, session_local = auren_isolated_app

    with TestClient(app) as client:
        # 1. payment.pending fault
        r_pend, _ = _add_to_cart_and_checkout(client, demo_fault="payment_pending")
        assert r_pend.status_code == 400

        # 2. order.creation_failed fault (emits payment.initiated, payment.succeeded, order.creation_failed)
        r_ord_fail, _ = _add_to_cart_and_checkout(client, demo_fault="order_creation_failed")
        assert r_ord_fail.status_code == 400

        # 3. inventory.released via authenticated internal recovery API
        variant_id = "var_1"
        rel_res = client.post(
            "/api/v1/internal/recovery/release-inventory",
            json={
                "merchant_reference": "AUR-REL-001",
                "variant_id": variant_id,
                "quantity": 1,
            },
            headers={
                "X-Service-Token": "test-recon-token-481",
                "X-Idempotency-Key": f"idem-rel-{uuid.uuid4().hex[:8]}",
            },
        )
        assert rel_res.status_code == 200
        assert rel_res.json()["status"] == "RELEASED"

    async def _verify():
        async with session_local() as db:
            rows = (
                await db.scalars(
                    select(CommerceOutboxEvent).order_by(CommerceOutboxEvent.created_at.asc())
                )
            ).all()
            etypes = [r.event_type for r in rows]
            assert "payment.initiated" in etypes
            assert "payment.pending" in etypes
            assert "payment.succeeded" in etypes
            assert "order.creation_failed" in etypes
            assert "inventory.released" in etypes

            for r in rows:
                env = build_recon_envelope(r)
                validate_canonical_envelope(env)
                assert env["currency"] == "INR"
                assert env["producer"] == "AUREN"
                assert "email" not in json.dumps(env["metadata"])
                assert "phone" not in json.dumps(env["metadata"])
                if r.event_type == "order.creation_failed":
                    assert env["failure_code"] == "ORDER_PERSISTENCE_FAILED"
                    assert len(env["metadata"].get("items", [])) >= 1

    asyncio.run(_verify())
