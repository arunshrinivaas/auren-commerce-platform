"""Milestone 13.5 tests: Post-Purchase Care Agent, verified care, reminders & privacy."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.commerce.database import AsyncSessionLocal
from app.commerce.intelligence.care import (
    NotificationProviderError,
    create_care_reminder,
)
from app.commerce.models import (
    AgentExecutionTraceModel,
    CareReminderModel,
    Customer,
    Order,
    OrderItem,
    Product,
)
from app.commerce.schemas.care import CareReminderCreateIn
from app.core.security import create_access_token
from app.main import app


async def _create_customer(email: str) -> tuple[Customer, str]:
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        c = Customer(
            id=str(uuid.uuid4()),
            email=email,
            first_name="Care",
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


async def _create_order_for_customer(
    customer: Customer, product: Product
) -> tuple[Order, OrderItem]:
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        o_id = str(uuid.uuid4())
        oi_id = str(uuid.uuid4())
        order = Order(
            id=o_id,
            order_number=f"AUR-TEST-{uuid.uuid4().hex[:8].upper()}",
            customer_id=customer.id,
            email=customer.email,
            status="DELIVERED",
            payment_status="SIMULATED",
            currency="INR",
            subtotal_paise=product.price_paise,
            shipping_paise=0,
            tax_paise=0,
            total_paise=product.price_paise,
            shipping_method="Standard",
            shipping_address_json="{}",
            created_at=now,
            updated_at=now,
        )
        item = OrderItem(
            id=oi_id,
            order_id=o_id,
            product_id=product.id,
            fulfillment_mode="READY_TO_WEAR",
            product_name=product.name,
            variant_label="M / Charcoal",
            sku=f"{product.sku_prefix}-M",
            quantity=1,
            unit_price_paise=product.price_paise,
            line_total_paise=product.price_paise,
            created_at=now,
        )
        session.add(order)
        session.add(item)
        await session.commit()
        await session.refresh(order)
        await session.refresh(item)
        return order, item


class _FailingNotificationProvider:
    async def schedule_reminder(self, reminder: CareReminderModel) -> str:
        raise NotificationProviderError("SMTP gateway unreachable")


@pytest.mark.asyncio
async def test_orders_ownership_and_verified_vs_unverified_care():
    cust_a, tok_a = await _create_customer(f"care-a-{uuid.uuid4()}@example.com")
    _, tok_b = await _create_customer(f"care-b-{uuid.uuid4()}@example.com")
    headers_a = {"Authorization": f"Bearer {tok_a}"}
    headers_b = {"Authorization": f"Bearer {tok_b}"}

    async with AsyncSessionLocal() as session:
        verified_prod = (
            await session.execute(
                select(Product)
                .where(Product.slug == "fine-merino-crewneck")
                .limit(1)
            )
        ).scalar_one()
        unverified_prod = (
            await session.execute(
                select(Product)
                .where(Product.approval_status != "APPROVED")
                .limit(1)
            )
        ).scalar_one()

    order_a, item_a = await _create_order_for_customer(cust_a, verified_prod)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # 1. Customer A retrieves orders
        r_orders = await client.get(
            "/api/v1/intelligence/care/orders", headers=headers_a
        )
        assert r_orders.status_code == 200
        assert any(o["order_id"] == order_a.id for o in r_orders.json())

        # 2. Customer B cannot access Customer A's order items
        r_b = await client.get(
            f"/api/v1/intelligence/care/orders/{order_a.id}/items",
            headers=headers_b,
        )
        assert r_b.status_code == 404

        # 3. Customer B cannot query care using Customer A's order_item_id
        r_b_item = await client.get(
            f"/api/v1/intelligence/care/products/{verified_prod.id}?order_item_id={item_a.id}",
            headers=headers_b,
        )
        assert r_b_item.status_code == 404

        # 4. Verified product care retrieval
        r_care = await client.get(
            f"/api/v1/intelligence/care/products/{verified_prod.id}?order_item_id={item_a.id}",
            headers=headers_a,
        )
        assert r_care.status_code == 200
        care = r_care.json()
        assert care["has_verified_care"] is True
        assert care["verification_status"] == "BRAND_VERIFIED"
        assert "merino" in (care["fabric_composition"] or "").lower()

        # 5. Unverified/pending product care -> honest fallback, zero fabricated specs
        r_unv = await client.get(
            f"/api/v1/intelligence/care/products/{unverified_prod.id}",
            headers=headers_a,
        )
        assert r_unv.status_code == 200
        unv = r_unv.json()
        assert unv["has_verified_care"] is False
        assert unv["verification_status"] == "UNVERIFIED"
        assert unv["washing_method"] is None
        assert "physical care label" in unv["fallback_guidance"].lower()


@pytest.mark.asyncio
async def test_ask_care_question_gateway_trace_and_history():
    cust, tok = await _create_customer(f"care-ask-{uuid.uuid4()}@example.com")
    headers = {"Authorization": f"Bearer {tok}"}

    async with AsyncSessionLocal() as session:
        prod = (
            await session.execute(
                select(Product)
                .where(Product.slug == "double-pleated-wool-trouser")
                .limit(1)
            )
        ).scalar_one()
        unverified_prod = (
            await session.execute(
                select(Product)
                .where(Product.approval_status != "APPROVED")
                .limit(1)
            )
        ).scalar_one()

    _, item = await _create_order_for_customer(cust, prod)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # Ask about stain treatment (not in verified spec -> must not fabricate)
        res = await client.post(
            "/api/v1/intelligence/care/ask",
            headers=headers,
            json={
                "product_id": prod.id,
                "order_item_id": item.id,
                "question": "How should I remove a coffee stain?",
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["verification_status"] == "BRAND_VERIFIED"
        assert "no verified stain-treatment" in data["answer"].lower()
        assert data["trace_id"]

        # Ask about unverified product -> must state verified care unavailable
        res2 = await client.post(
            "/api/v1/intelligence/care/ask",
            headers=headers,
            json={
                "product_id": unverified_prod.id,
                "question": "Can I machine wash this?",
            },
        )
        assert res2.status_code == 200
        assert res2.json()["has_verified_care"] is False
        assert "unavailable" in res2.json()["answer"].lower()

        # Verify Care History persisted
        hist_res = await client.get(
            "/api/v1/intelligence/care/history", headers=headers
        )
        assert hist_res.status_code == 200
        assert len(hist_res.json()) >= 2

    async with AsyncSessionLocal() as session:
        trace = await session.scalar(
            select(AgentExecutionTraceModel).where(
                AgentExecutionTraceModel.id == data["trace_id"]
            )
        )
        assert trace is not None
        assert trace.agent_name == "post_purchase_care"


@pytest.mark.asyncio
async def test_care_reminders_consent_idempotency_timezone_and_provider_failure():
    cust_a, tok_a = await _create_customer(f"care-rem-a-{uuid.uuid4()}@example.com")
    _, tok_b = await _create_customer(f"care-rem-b-{uuid.uuid4()}@example.com")
    headers_a = {"Authorization": f"Bearer {tok_a}"}
    headers_b = {"Authorization": f"Bearer {tok_b}"}

    async with AsyncSessionLocal() as session:
        prod = (
            await session.execute(
                select(Product)
                .where(Product.slug == "fine-merino-crewneck")
                .limit(1)
            )
        ).scalar_one()

    _, item_a = await _create_order_for_customer(cust_a, prod)
    sched_dt = (datetime.now(timezone.utc) + timedelta(days=5)).replace(
        tzinfo=None
    )

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # 1. Without CARE_REMINDERS consent -> 403
        r_no_consent = await client.post(
            "/api/v1/intelligence/care/reminders",
            headers=headers_a,
            json={
                "product_id": prod.id,
                "order_item_id": item_a.id,
                "title": "Check knitwear",
                "scheduled_for": sched_dt.isoformat(),
                "timezone": "Asia/Kolkata",
                "idempotency_key": "rem-1",
            },
        )
        assert r_no_consent.status_code == 403

        # 2. Grant CARE_REMINDERS consent
        r_c = await client.post(
            "/api/v1/account/consents",
            headers=headers_a,
            json={
                "consent_type": "CARE_REMINDERS",
                "granted": True,
                "policy_version": "2026-12",
            },
        )
        assert r_c.status_code in (200, 201)

        # 3. Create reminder with Asia/Kolkata timezone + idempotency
        r1 = await client.post(
            "/api/v1/intelligence/care/reminders",
            headers=headers_a,
            json={
                "product_id": prod.id,
                "order_item_id": item_a.id,
                "title": "Air out merino knit",
                "scheduled_for": sched_dt.isoformat(),
                "timezone": "Asia/Kolkata",
                "idempotency_key": "rem-1",
            },
        )
        assert r1.status_code == 201
        rem_id = r1.json()["id"]
        assert r1.json()["timezone"] == "Asia/Kolkata"
        assert r1.json()["delivery_status"] == "SCHEDULED"

        # Duplicate idempotency_key returns existing reminder
        r_dup = await client.post(
            "/api/v1/intelligence/care/reminders",
            headers=headers_a,
            json={
                "product_id": prod.id,
                "order_item_id": item_a.id,
                "title": "Air out merino knit",
                "scheduled_for": sched_dt.isoformat(),
                "timezone": "Asia/Kolkata",
                "idempotency_key": "rem-1",
            },
        )
        assert r_dup.status_code == 201
        assert r_dup.json()["id"] == rem_id

        # 4. Update reminder (disable)
        r_patch = await client.patch(
            f"/api/v1/intelligence/care/reminders/{rem_id}",
            headers=headers_a,
            json={"is_enabled": False, "title": "Air out merino knit (updated)"},
        )
        assert r_patch.status_code == 200
        assert r_patch.json()["is_enabled"] is False
        assert r_patch.json()["delivery_status"] == "DISABLED"

        # 5. Cross-customer isolation on delete
        r_del_b = await client.delete(
            f"/api/v1/intelligence/care/reminders/{rem_id}",
            headers=headers_b,
        )
        assert r_del_b.status_code == 404

        # 6. Owner deletes
        r_del_a = await client.delete(
            f"/api/v1/intelligence/care/reminders/{rem_id}",
            headers=headers_a,
        )
        assert r_del_a.status_code == 204

    # 7. Notification provider failure handling
    async with AsyncSessionLocal() as session:
        failed_rem = await create_care_reminder(
            session,
            cust_a,
            CareReminderCreateIn(
                product_id=prod.id,
                title="Provider failure check",
                scheduled_for=datetime.now(timezone.utc) + timedelta(days=2),
                timezone="UTC",
                idempotency_key=f"fail-{uuid.uuid4()}",
            ),
            notification_provider=_FailingNotificationProvider(),
        )
        assert failed_rem.delivery_status == "FAILED"
        assert "SMTP gateway unreachable" in (failed_rem.delivery_error or "")
