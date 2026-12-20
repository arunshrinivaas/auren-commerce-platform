"""Milestone 10 tests: synthetic demo review seeding, isolation, and aggregation."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

import pytest

from app.commerce.database import AsyncSessionLocal
from app.commerce.migrations.runner import run_commerce_migrations
from app.commerce.rag.tools import ProductSlugArgs, tool_get_published_review_insights
from app.commerce.seed_synthetic_reviews import (
    DEMO_CUSTOMER_ID,
    seed_synthetic_reviews,
)
from app.commerce.services.fit_service import _get_review_fit_consensus
from app.commerce.services.review_service import (
    ReviewForbiddenError,
    list_product_reviews,
    report_review,
    toggle_helpful_vote,
)
from app.core.config import get_settings

LIVE_DB = Path(__file__).resolve().parents[1] / "auren_commerce.db"


def test_seeder_idempotency_and_rollback_isolated_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "development")
    db_copy = tmp_path / "m10_test.db"
    shutil.copy2(LIVE_DB, db_copy)
    run_commerce_migrations(f"sqlite+aiosqlite:///{db_copy}")

    # Insert a genuine CUSTOMER review to verify rollback preserves it
    conn = sqlite3.connect(db_copy)
    cust_id = conn.execute("SELECT id FROM customers WHERE id != ? LIMIT 1", (DEMO_CUSTOMER_ID,)).fetchone()
    prod_id = conn.execute("SELECT id FROM products WHERE is_active = 1 LIMIT 1").fetchone()[0]
    if cust_id is None:
        conn.execute(
            """
            INSERT INTO customers (id, email, first_name, last_name, password_hash, role, is_active, created_at, updated_at)
            VALUES ('cust-real-1', 'real1@example.com', 'Real', 'Customer', 'hash', 'CUSTOMER', 1, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')
            """
        )
        real_cust_id = "cust-real-1"
    else:
        real_cust_id = cust_id[0]

    conn.execute(
        """
        INSERT INTO product_reviews (
            id, product_id, customer_id, order_item_id, rating, title, body,
            fit_feedback, verified_purchase, status, review_origin, reviewer_display_name,
            is_demo, helpful_count, report_count, created_at, updated_at
        ) VALUES (
            'real-rev-1', ?, ?, NULL, 5, 'Genuine review', 'Genuine body text here.',
            'TRUE_TO_SIZE', 1, 'PUBLISHED', 'CUSTOMER', NULL, 0, 0, 0,
            '2026-01-02T00:00:00Z', '2026-01-02T00:00:00Z'
        )
        """,
        (prod_id, real_cust_id),
    )
    conn.commit()
    conn.close()

    # Dry run + idempotent seed
    dry = seed_synthetic_reviews(db_copy, dry_run=True)
    assert dry["total_generated"] == 1000

    res1 = seed_synthetic_reviews(db_copy)
    assert res1["inserted"] == 0 or res1["inserted"] + res1["skipped"] == 1000

    res2 = seed_synthetic_reviews(db_copy)
    assert res2["inserted"] == 0
    assert res2["skipped"] == 1000

    # Rollback deletes ONLY SYNTHETIC_DEMO, preserving genuine CUSTOMER review
    rb = seed_synthetic_reviews(db_copy, rollback=True)
    assert rb["deleted"] == 1000

    conn = sqlite3.connect(db_copy)
    rem_synth = conn.execute("SELECT COUNT(*) FROM product_reviews WHERE review_origin = 'SYNTHETIC_DEMO'").fetchone()[0]
    rem_real = conn.execute("SELECT COUNT(*) FROM product_reviews WHERE id = 'real-rev-1'").fetchone()[0]
    conn.close()
    assert rem_synth == 0
    assert rem_real == 1


def test_seeder_refuses_production(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    with pytest.raises(RuntimeError, match="production"):
        seed_synthetic_reviews(tmp_path / "unused.db")


@pytest.mark.asyncio
async def test_live_aggregates_production_isolation_and_rag_exclusion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 1. Non-production with demo reviews enabled
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("AUREN_ENABLE_DEMO_REVIEWS", "true")
    get_settings.cache_clear()

    async with AsyncSessionLocal() as session:
        demo_summary = await list_product_reviews(session, "boxy-poplin-overshirt")
        assert demo_summary.demo_reviews_enabled is True
        assert demo_summary.genuine_review_count == 0
        assert demo_summary.genuine_review_average is None
        assert demo_summary.average_rating is None
        assert demo_summary.total_reviews == 0
        assert demo_summary.demo_review_count == 10
        assert demo_summary.demo_review_average is not None
        assert len(demo_summary.reviews) == 10
        assert all(r.review_origin == "SYNTHETIC_DEMO" for r in demo_summary.reviews)
        assert all(r.is_demo is True for r in demo_summary.reviews)
        assert all(r.verified_purchase is False for r in demo_summary.reviews)
        assert len(demo_summary.category_attribute_averages) == 6

        prod_id = demo_summary.reviews[0].product_id

        # Fit consensus excludes synthetic reviews
        fit_cons = await _get_review_fit_consensus(session, prod_id)
        assert fit_cons.sample_size == 0

        # RAG tool excludes synthetic reviews
        rag_rev = await tool_get_published_review_insights(session, ProductSlugArgs(slug="boxy-poplin-overshirt"))
        assert rag_rev is not None
        assert rag_rev["review_count"] == 0
        assert rag_rev["average_rating"] is None

        # Coming soon product still shows demo reviews when demo flag is enabled
        ritual_summary = await list_product_reviews(session, "daily-facial-cleanser")
        assert ritual_summary.is_coming_soon is True
        assert ritual_summary.demo_review_count == 10
        assert len(ritual_summary.reviews) == 10

    # 2. Production mode excludes synthetic reviews completely
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-prod-secret-key-at-least-32-chars")
    monkeypatch.setenv("AUREN_MEASUREMENT_KEY", "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")
    get_settings.cache_clear()

    async with AsyncSessionLocal() as session:
        prod_summary = await list_product_reviews(session, "boxy-poplin-overshirt")
        assert prod_summary.demo_reviews_enabled is False
        assert prod_summary.demo_review_count == 0
        assert prod_summary.demo_review_average is None
        assert prod_summary.genuine_review_count == 0
        assert prod_summary.reviews == []

        ritual_prod = await list_product_reviews(session, "daily-facial-cleanser")
        assert ritual_prod.demo_review_count == 0
        assert ritual_prod.reviews == []

    get_settings.cache_clear()
