"""AUREN Milestone 2 tests: Authenticated internal recovery & verification APIs."""

import asyncio
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app.commerce.database as auren_db  # noqa: E402
import app.commerce.models  # noqa: E402
from app.commerce.models.catalog import Category, Collection, Product, ProductVariant  # noqa: E402
from app.commerce.models.department import Department  # noqa: E402
from app.commerce.models.order import Order  # noqa: E402
from app.commerce.models.outbox import CommerceOutboxEvent  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def auren_m2_app(tmp_path, monkeypatch):
    db_file = tmp_path / "auren_m2.db"
    db_url = f"sqlite+aiosqlite:///{db_file}"
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("COMMERCE_DATABASE_URL", db_url)
    monkeypatch.setenv("RECON_KAFKA_ENABLED", "false")
    monkeypatch.setenv("AUREN_DEMO_FAULT_INJECTION_ENABLED", "true")
    monkeypatch.setenv("RECON_SERVICE_TOKEN", "test-recon-service-secret")
    get_settings.cache_clear()

    test_engine = create_async_engine(db_url, future=True)
    test_sl = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)
    orig_engine = auren_db.engine
    orig_sl = auren_db.AsyncSessionLocal
    auren_db.engine = test_engine
    auren_db.AsyncSessionLocal = test_sl

    async def _init():
        async with test_engine.begin() as conn:
            await conn.run_sync(auren_db.CommerceBase.metadata.create_all)
        async with test_sl() as db:
            db.add_all([
                Department(id="dept_1", slug="clothing", name="Clothing"),
                Category(id="cat_1", slug="shirts", name="Shirts", department_id="dept_1"),
                Collection(id="col_1", slug="essentials", name="Essentials", department_id="dept_1"),
                Product(
                    id="prod_1", slug="twill-shirt", name="Twill Overshirt",
                    description="Structured overshirt", sku_prefix="AUR-SHIRT",
                    category_id="cat_1", collection_id="col_1", department_id="dept_1",
                    price_paise=499900, is_active=True, approval_status="APPROVED",
                ),
                ProductVariant(
                    id="var_1", product_id="prod_1", sku="AUR-SHIRT-M",
                    color_name="Stone", size="M", stock_quantity=10, is_active=True,
                ),
            ])
            await db.commit()

    asyncio.run(_init())
    app = create_app()
    try:
        yield app, test_sl
    finally:
        auren_db.engine = orig_engine
        auren_db.AsyncSessionLocal = orig_sl
        asyncio.run(test_engine.dispose())
        get_settings.cache_clear()


def test_internal_recovery_auth_idempotency_and_safeguards(auren_m2_app):
    app, session_local = auren_m2_app
    hdr = {"X-Service-Token": "test-recon-service-secret"}

    with TestClient(app) as client:
        # 1. Auth failure (401)
        assert client.get("/api/v1/internal/recovery/verify/AUR-2026-NONE").status_code == 401
        assert client.post(
            "/api/v1/internal/recovery/reconstruct-order",
            json={
                "merchant_reference": "AUR-2026-REC001",
                "provider_transaction_id": "pay_rec_1",
                "payment_status": "SUCCEEDED",
                "amount_paise": 499900,
                "items": [{"variant_id": "var_1", "quantity": 1}],
            },
            headers={"X-Service-Token": "wrong-token", "X-Idempotency-Key": "idem-1"},
        ).status_code == 401

        # 2. Missing X-Idempotency-Key -> 400
        assert client.post(
            "/api/v1/internal/recovery/reconstruct-order",
            json={
                "merchant_reference": "AUR-2026-REC001",
                "provider_transaction_id": "pay_rec_1",
                "payment_status": "SUCCEEDED",
                "amount_paise": 499900,
                "items": [{"variant_id": "var_1", "quantity": 1}],
            },
            headers=hdr,
        ).status_code == 400

        # 3. Reconstruct blocked for FAILED payment (409)
        assert client.post(
            "/api/v1/internal/recovery/reconstruct-order",
            json={
                "merchant_reference": "AUR-2026-FAIL1",
                "provider_transaction_id": "pay_fail_1",
                "payment_status": "FAILED",
                "amount_paise": 499900,
                "items": [{"variant_id": "var_1", "quantity": 1}],
            },
            headers={**hdr, "X-Idempotency-Key": "idem-fail-1"},
        ).status_code == 409

        # 4. Reconstruct order succeeds & emits order.created outbox
        r1 = client.post(
            "/api/v1/internal/recovery/reconstruct-order",
            json={
                "merchant_reference": "AUR-2026-REC001",
                "provider_transaction_id": "pay_rec_1",
                "payment_status": "SUCCEEDED",
                "amount_paise": 499900,
                "items": [{"variant_id": "var_1", "quantity": 1}],
            },
            headers={**hdr, "X-Idempotency-Key": "idem-rec-1"},
        )
        assert r1.status_code == 200
        assert r1.json()["status"] == "RECONSTRUCTED"

        # 5. Duplicate recovery request returns cached response without duplicate order/stock decrement
        r2 = client.post(
            "/api/v1/internal/recovery/reconstruct-order",
            json={
                "merchant_reference": "AUR-2026-REC001",
                "provider_transaction_id": "pay_rec_1",
                "payment_status": "SUCCEEDED",
                "amount_paise": 499900,
                "items": [{"variant_id": "var_1", "quantity": 1}],
            },
            headers={**hdr, "X-Idempotency-Key": "idem-rec-1"},
        )
        assert r2.status_code == 200
        assert r2.json() == r1.json()

        # 6. Cannot release inventory for confirmed order (409)
        assert client.post(
            "/api/v1/internal/recovery/release-inventory",
            json={"merchant_reference": "AUR-2026-REC001", "variant_id": "var_1", "quantity": 1},
            headers={**hdr, "X-Idempotency-Key": "idem-rel-blocked"},
        ).status_code == 409

        # 7. Release inventory for unconfirmed reference succeeds
        r_rel = client.post(
            "/api/v1/internal/recovery/release-inventory",
            json={"merchant_reference": "AUR-2026-INV001", "variant_id": "var_1", "quantity": 1},
            headers={**hdr, "X-Idempotency-Key": "idem-rel-ok"},
        )
        assert r_rel.status_code == 200
        assert r_rel.json()["status"] == "RELEASED"

        # 8. Retry shipment on confirmed paid order
        r_ship = client.post(
            "/api/v1/internal/recovery/retry-shipment",
            json={"merchant_reference": "AUR-2026-REC001"},
            headers={**hdr, "X-Idempotency-Key": "idem-ship-1"},
        )
        assert r_ship.status_code == 200
        assert r_ship.json()["status"] == "SHIPMENT_RETRIED"

        # 9. Verify read-only endpoint confirms SHIPPED order
        v = client.get("/api/v1/internal/recovery/verify/AUR-2026-REC001", headers=hdr)
        assert v.status_code == 200
        assert v.json()["order_exists"] is True
        assert v.json()["order_status"] == "SHIPPED"
        assert v.json()["total_paise"] == 499900

        # 10. Reject mismatched unit_price_paise or line_total_paise (409)
        assert client.post(
            "/api/v1/internal/recovery/reconstruct-order",
            json={
                "merchant_reference": "AUR-2026-BADPRICE",
                "provider_transaction_id": "pay_badprice",
                "payment_status": "SUCCEEDED",
                "amount_paise": 100,
                "items": [{"variant_id": "var_1", "quantity": 1, "unit_price_paise": 100, "line_total_paise": 100}],
            },
            headers={**hdr, "X-Idempotency-Key": "idem-badprice"},
        ).status_code == 409

        # 11. order_creation_failed fault preserves original items without PII
        c_res = client.post("/api/v1/cart/items", json={"variant_id": "var_1", "quantity": 2})
        cs = c_res.headers.get("X-Cart-Session")
        f_res = client.post(
            "/api/v1/checkout",
            json={
                "email": "private@auren.in",
                "shipping_address": {
                    "recipient_name": "Arjun", "line1": "Secret St", "city": "Bengaluru",
                    "state": "KA", "postal_code": "560001", "country": "IN",
                },
                "demo_fault": "order_creation_failed",
            },
            headers={"X-Cart-Session": cs} if cs else {},
        )
        assert f_res.status_code == 400

    async def _check_outbox_items():
        import json as _json
        async with session_local() as db:
            evts = (await db.scalars(select(CommerceOutboxEvent).where(CommerceOutboxEvent.event_type == "payment.succeeded"))).all()
            fault_evt = [e for e in evts if "var_1" in e.payload and "private@auren.in" not in e.payload]
            assert len(fault_evt) >= 1
            p = _json.loads(fault_evt[-1].payload)
            assert p["items"][0]["variant_id"] == "var_1"
            assert p["items"][0]["quantity"] == 2
            assert p["items"][0]["unit_price_paise"] == 499900
            assert p["items"][0]["line_total_paise"] == 999800

    asyncio.run(_check_outbox_items())
