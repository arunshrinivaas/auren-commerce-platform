"""Milestone 12 tests: public review exclusion, product enquiry workflow, and unfulfilled checkout guard."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.commerce.database import AsyncSessionLocal
from app.commerce.services.review_service import list_product_reviews
from app.core.config import get_settings
from app.main import app


@pytest.mark.asyncio
async def test_public_reviews_exclude_synthetic_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AUREN_ENABLE_DEMO_REVIEWS", raising=False)
    monkeypatch.setenv("ENVIRONMENT", "development")
    get_settings.cache_clear()

    async with AsyncSessionLocal() as session:
        summary = await list_product_reviews(session, "boxy-poplin-overshirt")
        assert summary.demo_reviews_enabled is False
        assert summary.demo_review_count == 0
        assert summary.demo_review_average is None
        assert summary.genuine_review_count == 0
        assert summary.average_rating is None
        assert summary.reviews == []

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/products/boxy-poplin-overshirt/reviews")
        assert resp.status_code == 200
        data = resp.json()
        assert data["reviews"] == []
        assert data["total_reviews"] == 0
        assert data["average_rating"] is None
        assert data["demo_review_count"] == 0

    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_product_enquiry_requires_consent_and_records_enquiry() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        bad = await client.post(
            "/api/v1/products/daily-facial-cleanser/enquire",
            json={
                "customer_name": "Test Client",
                "customer_email": "client.m12@example.com",
                "message": "Interested in batch availability.",
                "consent_granted": False,
            },
        )
        assert bad.status_code == 400

        ok = await client.post(
            "/api/v1/products/daily-facial-cleanser/enquire",
            json={
                "customer_name": "Test Client",
                "customer_email": "client.m12@example.com",
                "message": "Interested in batch availability.",
                "consent_granted": True,
            },
        )
        assert ok.status_code == 201
        payload = ok.json()
        assert payload["status"] == "NEW"
        assert payload["consent_granted"] is True
        assert payload["customer_email"] == "client.m12@example.com"
