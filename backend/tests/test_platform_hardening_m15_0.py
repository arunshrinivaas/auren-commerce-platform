"""Milestone 15.0 tests: Platform hardening, circuit breaker, retries, observability, retention & concurrency."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.commerce.database import AsyncSessionLocal
from app.commerce.intelligence.gateway import (
    CIRCUIT_BREAKER,
    GatewayCircuitOpenError,
    retry_with_backoff,
)
from app.commerce.intelligence.observability import redact_sensitive_dict
from app.commerce.models import BehaviouralEventModel, Customer
from app.commerce.services.personalisation_service import purge_expired_behavioural_events
from app.core.security import create_access_token
from app.main import app


async def _create_customer(email: str) -> tuple[Customer, str]:
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        c = Customer(
            id=str(uuid.uuid4()),
            email=email,
            first_name="Hard",
            last_name="Tester",
            password_hash="not-for-login",
            role="CUSTOMER",
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        session.add(c)
        await session.commit()
        await session.refresh(c)
        return c, create_access_token(c.id, {"role": c.role})[0]


@pytest.mark.asyncio
async def test_registry_completeness_and_readiness_022():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        r_cap = await client.get("/api/v1/intelligence/capabilities")
        assert r_cap.status_code == 200
        names = {c["agent_name"] for c in r_cap.json()}
        for expected in (
            "personal_stylist",
            "outfit_visualizer",
            "fit_intelligence",
            "post_purchase_care",
            "personalisation_engine",
            "commerce_intelligence",
            "commerce_workflows",
        ):
            assert expected in names

        r_ready = await client.get("/api/v1/ready")
        assert r_ready.status_code == 200
        assert r_ready.json()["schema_version"] == "022_autonomous_workflows"


@pytest.mark.asyncio
async def test_retry_with_backoff_and_circuit_breaker_isolation():
    # 1. Transient failure recovers on 3rd attempt
    attempts = 0

    async def _flaky() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RuntimeError("transient error")
        return "ok"

    res, retry_count = await retry_with_backoff(
        _flaky, max_retries=2, base_delay_seconds=0.001, jitter_seconds=0.0
    )
    assert res == "ok"
    assert retry_count == 2

    # 2. Circuit breaker trips after threshold
    cb_key = f"test-provider-{uuid.uuid4().hex[:6]}"

    async def _always_fail() -> None:
        raise RuntimeError("provider down")

    for _ in range(3):
        with pytest.raises(RuntimeError):
            await retry_with_backoff(
                _always_fail,
                max_retries=0,
                base_delay_seconds=0.001,
                circuit_key=cb_key,
            )

    assert CIRCUIT_BREAKER.is_open(cb_key) is True
    with pytest.raises(GatewayCircuitOpenError):
        await retry_with_backoff(
            _always_fail, max_retries=0, circuit_key=cb_key
        )
    CIRCUIT_BREAKER.record_success(cb_key)


@pytest.mark.asyncio
async def test_observability_redaction_metrics_and_retention_purge():
    redacted = redact_sensitive_dict(
        {
            "chest_cm": 102.0,
            "token": "jwt-secret",
            "agent": "fit_intelligence",
        }
    )
    assert redacted["chest_cm"] == "[REDACTED]"
    assert redacted["token"] == "[REDACTED]"
    assert redacted["agent"] == "fit_intelligence"

    cust, _ = await _create_customer(f"hard-ret-{uuid.uuid4()}@example.com")
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        ev = BehaviouralEventModel(
            id=str(uuid.uuid4()),
            customer_id=cust.id,
            event_type="PRODUCT_VIEW",
            category_slug="shirts",
            dedup_key=f"exp-{uuid.uuid4()}",
            expires_at=now - timedelta(days=1),
            created_at=now - timedelta(days=91),
        )
        session.add(ev)
        await session.commit()

        purged = await purge_expired_behavioural_events(session)
        assert purged >= 1

        remaining = await session.scalar(
            select(BehaviouralEventModel).where(BehaviouralEventModel.id == ev.id)
        )
        assert remaining is None

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        r_m = await client.get("/api/v1/intelligence/metrics")
        assert r_m.status_code == 200
        assert "total_executions" in r_m.json()
        assert "circuit_breakers" in r_m.json()


@pytest.mark.asyncio
async def test_concurrent_assistant_isolation():
    _, tok_a = await _create_customer(f"conc-a-{uuid.uuid4()}@example.com")
    _, tok_b = await _create_customer(f"conc-b-{uuid.uuid4()}@example.com")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        r_a, r_b = await asyncio.gather(
            client.post(
                "/api/v1/intelligence/assistant/chat",
                headers={"Authorization": f"Bearer {tok_a}"},
                json={
                    "message": "Find me something suitable for a dinner.",
                    "context": {"page_context": "shop"},
                    "history": [],
                },
            ),
            client.post(
                "/api/v1/intelligence/assistant/chat",
                headers={"Authorization": f"Bearer {tok_b}"},
                json={
                    "message": "Which size should I buy?",
                    "context": {
                        "page_context": "pdp",
                        "product_slug": "fine-merino-crewneck",
                    },
                    "history": [],
                },
            ),
        )
        assert r_a.status_code == 200
        assert r_b.status_code == 200
        assert r_a.json()["session_id"] != r_b.json()["session_id"]
