"""Milestone 14.3 tests: Personalisation Engine, consent, events, ranking, decay & assistant."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.commerce.database import AsyncSessionLocal
from app.commerce.models import BehaviouralEventModel, Customer
from app.commerce.services.personalisation_service import _decay_factor
from app.core.security import create_access_token
from app.main import app


async def _create_customer(email: str) -> tuple[Customer, str]:
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        c = Customer(
            id=str(uuid.uuid4()),
            email=email,
            first_name="Pers",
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
async def test_event_consent_deduplication_and_profile_reset():
    cust_a, tok_a = await _create_customer(f"pers-a-{uuid.uuid4()}@example.com")
    _, tok_b = await _create_customer(f"pers-b-{uuid.uuid4()}@example.com")
    headers_a = {"Authorization": f"Bearer {tok_a}"}
    headers_b = {"Authorization": f"Bearer {tok_b}"}

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # 1. Without BEHAVIOURAL_PERSONALISATION consent -> not recorded
        r_no = await client.post(
            "/api/v1/personalisation/events",
            headers=headers_a,
            json={
                "event_type": "PRODUCT_VIEW",
                "category_slug": "knitwear",
                "dedup_key": "view-1",
            },
        )
        assert r_no.status_code == 200
        assert r_no.json()["recorded"] is False

        # 2. Enable consents
        r_c = await client.post(
            "/api/v1/personalisation/consent",
            headers=headers_a,
            json={"personalisation_consent": True, "behavioural_consent": True},
        )
        assert r_c.status_code == 200
        assert r_c.json()["behavioural_consent"] is True

        # 3. Record event + deduplicate
        r_ev1 = await client.post(
            "/api/v1/personalisation/events",
            headers=headers_a,
            json={
                "event_type": "PRODUCT_VIEW",
                "category_slug": "knitwear",
                "dedup_key": "view-1",
            },
        )
        assert r_ev1.status_code == 200
        assert r_ev1.json()["recorded"] is True

        r_ev2 = await client.post(
            "/api/v1/personalisation/events",
            headers=headers_a,
            json={
                "event_type": "PRODUCT_VIEW",
                "category_slug": "knitwear",
                "dedup_key": "view-1",
            },
        )
        assert r_ev2.status_code == 200
        assert r_ev2.json()["recorded"] is False

        # 4. Update explicit preferences (Customer B remains isolated)
        await client.put(
            "/api/v1/personalisation/preferences",
            headers=headers_a,
            json={"preferred_categories": ["knitwear"], "budget_max_paise": 1500000},
        )
        r_b = await client.get(
            "/api/v1/personalisation/preferences", headers=headers_b
        )
        assert r_b.json()["preferred_categories"] == []

        # 5. Reset deletes events and clears preferences
        r_rst = await client.post(
            "/api/v1/personalisation/reset", headers=headers_a
        )
        assert r_rst.status_code == 200
        assert r_rst.json()["preferred_categories"] == []
        assert r_rst.json()["budget_max_paise"] is None

    async with AsyncSessionLocal() as session:
        rem = (
            await session.scalars(
                select(BehaviouralEventModel).where(
                    BehaviouralEventModel.customer_id == cust_a.id
                )
            )
        ).all()
        assert len(rem) == 0


@pytest.mark.asyncio
async def test_ranking_exclusions_budget_cold_start_and_assistant():
    _, tok = await _create_customer(f"pers-rank-{uuid.uuid4()}@example.com")
    headers = {"Authorization": f"Bearer {tok}"}

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # Cold-start guest
        r_guest = await client.get("/api/v1/personalisation/recommendations")
        assert r_guest.status_code == 200
        assert r_guest.json()["is_cold_start"] is True
        assert len(r_guest.json()["items"]) >= 1

        # Grant consent and set explicit knitwear preference + budget + exclusion
        await client.post(
            "/api/v1/personalisation/consent",
            headers=headers,
            json={"personalisation_consent": True, "behavioural_consent": True},
        )
        await client.put(
            "/api/v1/personalisation/preferences",
            headers=headers,
            json={
                "preferred_categories": ["knitwear"],
                "excluded_categories": ["outerwear"],
                "budget_max_paise": 1200000,
            },
        )

        r_rec = await client.get(
            "/api/v1/personalisation/recommendations", headers=headers
        )
        assert r_rec.status_code == 200
        data = r_rec.json()
        assert data["is_personalised"] is True
        assert data["items"][0]["category_slug"] == "knitwear"
        assert len(data["items"][0]["explicit_reasons"]) >= 1
        for item in data["items"]:
            assert item["category_slug"] != "outerwear"
            assert item["price_paise"] <= 1200000

        # Assistant integration
        r_ast = await client.post(
            "/api/v1/intelligence/assistant/chat",
            headers=headers,
            json={
                "message": "Show me something similar to what I usually wear.",
                "context": {"page_context": "shop"},
                "history": [],
            },
        )
        assert r_ast.status_code == 200
        assert "personalisation_engine" in r_ast.json()["specialists_used"]
        assert "explicit preferences" in r_ast.json()["answer"].lower()


def test_recency_decay_monotonic():
    now = datetime.now(timezone.utc)
    recent = _decay_factor(now - timedelta(days=1), now)
    older = _decay_factor(now - timedelta(days=45), now)
    assert recent > older > 0.0
