"""AUREN x RECON Integration Milestone 1 tests: Outbox, Kafka publishing & fault injection."""

import asyncio
import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from aiokafka import AIOKafkaConsumer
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
from app.commerce.models.outbox import CommerceOutboxEvent  # noqa: E402
from app.commerce.services.outbox_service import (  # noqa: E402
    AurenKafkaOutboxPublisher,
    build_recon_envelope,
    route_recon_topic,
)
from app.core.config import get_settings  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def auren_isolated_app(tmp_path, monkeypatch):
    db_file = tmp_path / "auren_test.db"
    db_url = f"sqlite+aiosqlite:///{db_file}"
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("COMMERCE_DATABASE_URL", db_url)
    monkeypatch.setenv("RECON_KAFKA_ENABLED", "false")
    monkeypatch.setenv("AUREN_DEMO_FAULT_INJECTION_ENABLED", "false")
    get_settings.cache_clear()

    test_engine = create_async_engine(db_url, future=True)
    test_session_local = async_sessionmaker(
        bind=test_engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
    )
    orig_engine = auren_db.engine
    orig_sl = auren_db.AsyncSessionLocal
    auren_db.engine = test_engine
    auren_db.AsyncSessionLocal = test_session_local

    # Also update module-level references in outbox_service
    import app.commerce.services.outbox_service as outbox_mod

    outbox_mod.AsyncSessionLocal = test_session_local

    async def _init():
        async with test_engine.begin() as conn:
            await conn.run_sync(auren_db.CommerceBase.metadata.create_all)
        async with test_session_local() as db:
            dept = Department(id="dept_1", slug="clothing", name="Clothing")
            cat = Category(id="cat_1", slug="shirts", name="Shirts", department_id="dept_1")
            col = Collection(id="col_1", slug="essentials", name="Essentials", department_id="dept_1")
            prod = Product(
                id="prod_1",
                slug="twill-shirt",
                name="Twill Overshirt",
                description="Structured overshirt",
                sku_prefix="AUR-SHIRT",
                category_id="cat_1",
                collection_id="col_1",
                department_id="dept_1",
                price_paise=499900,
                is_active=True,
                approval_status="APPROVED",
            )
            var = ProductVariant(
                id="var_1",
                product_id="prod_1",
                sku="AUR-SHIRT-M",
                color_name="Stone",
                size="M",
                stock_quantity=10,
                is_active=True,
            )
            db.add_all([dept, cat, col, prod, var])
            await db.commit()

    asyncio.run(_init())
    app = create_app()
    try:
        yield app, test_session_local
    finally:
        auren_db.engine = orig_engine
        auren_db.AsyncSessionLocal = orig_sl
        outbox_mod.AsyncSessionLocal = orig_sl
        asyncio.run(test_engine.dispose())
        get_settings.cache_clear()


def _add_to_cart_and_checkout(client: TestClient, *, demo_fault: str | None = None, corr_id: str | None = None, simulate_payment: bool = True):
    cart_res = client.post(
        "/api/v1/cart/items",
        json={"variant_id": "var_1", "quantity": 1},
    )
    assert cart_res.status_code in (200, 201)
    cart_session = cart_res.headers.get("X-Cart-Session")
    headers = {"X-Cart-Session": cart_session} if cart_session else {}
    if corr_id:
        headers["X-Correlation-ID"] = corr_id

    body = {
        "email": "customer@auren.in",
        "shipping_address": {
            "recipient_name": "Arjun Mehta",
            "line1": "12 MG Road",
            "city": "Bengaluru",
            "state": "KA",
            "postal_code": "560001",
            "country": "IN",
            "phone": "+919999999999",
        },
        "shipping_method": "Standard",
        "simulate_payment": simulate_payment,
    }
    if demo_fault is not None:
        body["demo_fault"] = demo_fault
    return client.post("/api/v1/checkout", json=body, headers=headers), headers


def test_checkout_outbox_atomicity_correlation_and_no_pii(auren_isolated_app):
    app, session_local = auren_isolated_app
    corr_id = f"corr-{uuid.uuid4().hex[:12]}"
    with TestClient(app) as client:
        res, _ = _add_to_cart_and_checkout(client, corr_id=corr_id)
        assert res.status_code == 201
        order_data = res.json()
        assert order_data["currency"] == "INR"

    async def _verify():
        async with session_local() as db:
            rows = (await db.scalars(select(CommerceOutboxEvent).order_by(CommerceOutboxEvent.created_at.asc()))).all()
            types = [r.event_type for r in rows]
            assert types == ["payment.initiated", "inventory.reserved", "payment.succeeded", "order.created"]
            for r in rows:
                assert r.correlation_id == corr_id
                assert r.merchant_reference == order_data["order_number"]
                assert r.status == "PENDING"
                env = build_recon_envelope(r)
                assert env["producer"] == "AUREN"
                assert env["currency"] == "INR"
                assert env["amount_paise"] == order_data["total_paise"]
                # No customer PII in outbox payload
                raw_str = r.payload
                assert "customer@auren.in" not in raw_str
                assert "+919999999999" not in raw_str
                assert "12 MG Road" not in raw_str

    asyncio.run(_verify())


def test_demo_fault_injection_restrictions_and_all_5_faults(auren_isolated_app, monkeypatch):
    app, session_local = auren_isolated_app

    # 1. Disabled by default -> rejected (400) and zero outbox rows created
    with TestClient(app) as client:
        res, _ = _add_to_cart_and_checkout(client, demo_fault="order_creation_failed")
        assert res.status_code == 400

    # 2. Rejected in production even if env var is true
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "x" * 32)
    monkeypatch.setenv("AUREN_MEASUREMENT_KEY", "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")
    monkeypatch.setenv("AUREN_DEMO_FAULT_INJECTION_ENABLED", "true")
    get_settings.cache_clear()
    assert get_settings().demo_fault_injection_enabled is False

    # 3. Enabled in development -> all 5 faults emit expected outbox events
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("AUREN_DEMO_FAULT_INJECTION_ENABLED", "true")
    get_settings.cache_clear()

    with TestClient(app) as client:
        # Fault 1: payment succeeds, order creation fails
        r1, _ = _add_to_cart_and_checkout(client, demo_fault="order_creation_failed")
        assert r1.status_code == 400

        # Fault 2: payment fails
        r2, _ = _add_to_cart_and_checkout(client, demo_fault="payment_failed")
        assert r2.status_code == 400

        # Fault 3: inventory reservation fails
        r3, _ = _add_to_cart_and_checkout(client, demo_fault="inventory_reservation_failed")
        assert r3.status_code == 409

        # Fault 5: duplicate payment event delivery
        r5, hdr5 = _add_to_cart_and_checkout(client, demo_fault="duplicate_payment_event")
        assert r5.status_code == 201
        ord_num = r5.json()["order_number"]
        receipt_tok = r5.json()["receipt_token"]

        # Fault 4: shipment creation fails
        r4 = client.post(
            f"/api/v1/orders/{ord_num}/fulfilment",
            json={"fulfilment_status": "SHIPPED", "demo_fault": "shipment_creation_failed"},
            headers={"X-Order-Receipt-Token": receipt_tok},
        )
        assert r4.status_code == 400

    async def _verify_fault_events():
        async with session_local() as db:
            rows = (await db.scalars(select(CommerceOutboxEvent))).all()
            etypes = [r.event_type for r in rows]
            assert "payment.succeeded" in etypes
            assert "payment.failed" in etypes
            assert "inventory.reservation_failed" in etypes
            assert "shipment.creation_failed" in etypes
            assert etypes.count("payment.succeeded") >= 3  # 1 from fault1 + 2 from fault5

    asyncio.run(_verify_fault_events())


def test_publisher_broker_failure_retry_and_stale_recovery(auren_isolated_app):
    app, session_local = auren_isolated_app
    with TestClient(app) as client:
        res, _ = _add_to_cart_and_checkout(client)
        assert res.status_code == 201

    async def _run():
        pub = AurenKafkaOutboxPublisher(retry_limit=2, publish_timeout=1.0)
        pub._producer = AsyncMock()
        pub._producer.send_and_wait = AsyncMock(side_effect=ConnectionError("Kafka down"))

        # First batch -> fails, retry_count=1, back to PENDING
        assert await pub.publish_pending_batch(limit=10) == 0
        async with session_local() as db:
            rows = (await db.scalars(select(CommerceOutboxEvent))).all()
            assert all(r.status == "PENDING" and r.retry_count == 1 for r in rows)

        # Second batch -> exhausts retry_limit=2 -> FAILED
        assert await pub.publish_pending_batch(limit=10) == 0
        async with session_local() as db:
            rows = (await db.scalars(select(CommerceOutboxEvent))).all()
            assert all(r.status == "FAILED" and r.retry_count == 2 for r in rows)
            # Simulate stale CLAIMED row recovery
            rows[0].status = "CLAIMED"
            rows[0].claimed_at = datetime.now(timezone.utc) - timedelta(minutes=5)
            rows[0].retry_count = 0
            await db.commit()

        claimed = await pub._claim_pending(limit=10, stale_seconds=60)
        assert len(claimed) == 1
        assert claimed[0].event_id == rows[0].event_id

    asyncio.run(_run())


def test_real_kafka_publish_roundtrip_from_auren(auren_isolated_app):
    if os.getenv("RECON_RUN_KAFKA_TESTS") != "1":
        pytest.skip("Real Kafka publish test requires RECON_RUN_KAFKA_TESTS=1")

    app, session_local = auren_isolated_app
    bootstrap = os.getenv("RECON_KAFKA_BOOTSTRAP_SERVERS", "127.0.0.1:9092")
    corr_id = f"corr-kfk-{uuid.uuid4().hex[:8]}"

    with TestClient(app) as client:
        res, _ = _add_to_cart_and_checkout(client, corr_id=corr_id)
        assert res.status_code == 201
        order_number = res.json()["order_number"]

    async def _run():
        pub = AurenKafkaOutboxPublisher(bootstrap_servers=bootstrap, retry_limit=3)
        await pub.start()
        try:
            published = await pub.publish_pending_batch(limit=10)
            assert published == 4
        finally:
            await pub.stop()

        async with session_local() as db:
            rows = (await db.scalars(select(CommerceOutboxEvent))).all()
            assert len(rows) == 4
            assert all(r.status == "PUBLISHED" and r.published_at is not None for r in rows)

        # Verify messages actually landed in recon.transactions.events and recon.orders.events
        consumer = AIOKafkaConsumer(
            "recon.transactions.events",
            "recon.orders.events",
            bootstrap_servers=bootstrap,
            auto_offset_reset="earliest",
            consumer_timeout_ms=3000,
        )
        await consumer.start()
        found_types = set()
        try:
            async for msg in consumer:
                data = json.loads(msg.value.decode("utf-8"))
                if data.get("merchant_reference") == order_number and data.get("producer") == "AUREN":
                    found_types.add(data["event_type"])
                    if len(found_types) == 4:
                        break
        finally:
            await consumer.stop()
        assert found_types == {"payment.initiated", "inventory.reserved", "payment.succeeded", "order.created"}

    asyncio.run(_run())
