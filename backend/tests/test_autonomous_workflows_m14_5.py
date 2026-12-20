"""Milestone 14.5 tests: Autonomous Commerce Workflows, approvals, retry, resume & safety."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.commerce.database import AsyncSessionLocal
from app.commerce.intelligence.gateway import GatewayConflictError
from app.commerce.intelligence.workflows import (
    approve_and_execute_workflow,
    create_workflow,
    resume_workflow,
)
from app.commerce.models import CommerceWorkflowModel, Customer
from app.commerce.schemas.workflow import WorkflowApproveIn, WorkflowCreateIn
from app.core.security import create_access_token
from app.main import app


async def _create_customer(email: str) -> tuple[Customer, str]:
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        c = Customer(
            id=str(uuid.uuid4()),
            email=email,
            first_name="Workflow",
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
async def test_shopping_list_workflow_idempotency_approval_and_replay():
    _, tok_a = await _create_customer(f"wf-a-{uuid.uuid4()}@example.com")
    _, tok_b = await _create_customer(f"wf-b-{uuid.uuid4()}@example.com")
    headers_a = {"Authorization": f"Bearer {tok_a}"}
    headers_b = {"Authorization": f"Bearer {tok_b}"}

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # 1. Create shopping list workflow (idempotent)
        r1 = await client.post(
            "/api/v1/workflows",
            headers=headers_a,
            json={
                "workflow_type": "SHOPPING_LIST",
                "goal_prompt": "Smart casual shopping list under 15000",
                "budget_max_inr": 15000,
                "idempotency_key": "wf-list-1",
            },
        )
        assert r1.status_code == 201
        wf = r1.json()
        assert wf["status"] == "AWAITING_APPROVAL"

        r_dup = await client.post(
            "/api/v1/workflows",
            headers=headers_a,
            json={
                "workflow_type": "SHOPPING_LIST",
                "goal_prompt": "Smart casual shopping list under 15000",
                "budget_max_inr": 15000,
                "idempotency_key": "wf-list-1",
            },
        )
        assert r_dup.status_code == 201
        assert r_dup.json()["id"] == wf["id"]

        # 2. Cross-customer ownership isolation
        r_b = await client.get(f"/api/v1/workflows/{wf['id']}", headers=headers_b)
        assert r_b.status_code == 403

        # 3. Hash mismatch rejected
        r_bad_hash = await client.post(
            f"/api/v1/workflows/{wf['id']}/approve",
            headers=headers_a,
            json={"expected_payload_hash": "tampered_hash"},
        )
        assert r_bad_hash.status_code == 409

        # 4. Approve & execute -> saves to Wishlist, NEVER mutates Cart
        r_app = await client.post(
            f"/api/v1/workflows/{wf['id']}/approve",
            headers=headers_a,
            json={"expected_payload_hash": wf["payload_hash"]},
        )
        assert r_app.status_code == 200
        assert r_app.json()["status"] == "COMPLETED"

        # 5. Replay protection
        r_rep = await client.post(
            f"/api/v1/workflows/{wf['id']}/approve",
            headers=headers_a,
            json={"expected_payload_hash": wf["payload_hash"]},
        )
        assert r_rep.status_code == 409

        # Verify cart remained untouched
        cart_r = await client.get("/api/v1/cart", headers=headers_a)
        assert cart_r.json()["item_count"] == 0


@pytest.mark.asyncio
async def test_workflow_expiry_cancellation_and_consent_enforcement():
    cust, tok = await _create_customer(f"wf-exp-{uuid.uuid4()}@example.com")
    headers = {"Authorization": f"Bearer {tok}"}

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # 1. Cancel workflow
        r_c = await client.post(
            "/api/v1/workflows",
            headers=headers,
            json={
                "workflow_type": "OUTFIT_PLANNING",
                "goal_prompt": "Create three outfits for office week",
            },
        )
        assert r_c.status_code == 201
        wf_id = r_c.json()["id"]
        r_cancel = await client.post(
            f"/api/v1/workflows/{wf_id}/cancel", headers=headers
        )
        assert r_cancel.status_code == 200
        assert r_cancel.json()["status"] == "CANCELLED"

        # 2. Care reminder workflow without CARE_REMINDERS consent -> step fails cleanly
        r_care = await client.post(
            "/api/v1/workflows",
            headers=headers,
            json={
                "workflow_type": "CARE_REMINDER_PLAN",
                "goal_prompt": "Remind me to inspect merino knit",
            },
        )
        assert r_care.status_code == 201
        care_wf = r_care.json()
        r_care_app = await client.post(
            f"/api/v1/workflows/{care_wf['id']}/approve",
            headers=headers,
            json={"expected_payload_hash": care_wf["payload_hash"]},
        )
        assert r_care_app.status_code == 200
        assert r_care_app.json()["status"] == "PARTIALLY_COMPLETED"

        # 3. Expired approval rejection
        r_exp = await client.post(
            "/api/v1/workflows",
            headers=headers,
            json={
                "workflow_type": "SHOPPING_LIST",
                "goal_prompt": "Weekend list",
            },
        )
        exp_wf = r_exp.json()

    async with AsyncSessionLocal() as session:
        row = await session.scalar(
            select(CommerceWorkflowModel).where(
                CommerceWorkflowModel.id == exp_wf["id"]
            )
        )
        row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        await session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        r_exp_app = await client.post(
            f"/api/v1/workflows/{exp_wf['id']}/approve",
            headers=headers,
            json={"expected_payload_hash": exp_wf["payload_hash"]},
        )
        assert r_exp_app.status_code == 409


@pytest.mark.asyncio
async def test_step_retry_partial_failure_resumability_and_assistant():
    cust, tok = await _create_customer(f"wf-res-{uuid.uuid4()}@example.com")
    headers = {"Authorization": f"Bearer {tok}"}

    async with AsyncSessionLocal() as session:
        wf = await create_workflow(
            session,
            cust,
            WorkflowCreateIn(
                workflow_type="PERSONAL_SHOPPING",
                goal_prompt="Complete weekend outfit",
                budget_max_inr=15000,
            ),
        )

        # Simulate step 2 failing on all retries -> PARTIALLY_COMPLETED
        async def _flaky_override(step, _plan):
            if step.step_key == "visualise_personal_look":
                raise RuntimeError("Transient visual provider error")
            return {"ok": True}

        partial = await approve_and_execute_workflow(
            session,
            cust,
            wf.id,
            WorkflowApproveIn(expected_payload_hash=wf.payload_hash),
            step_executor_override=_flaky_override,
        )
        assert partial.status == "PARTIALLY_COMPLETED"
        assert partial.steps[1].status == "COMPLETED"
        assert partial.steps[2].status == "FAILED"
        assert partial.steps[2].attempts == 3

        # Resume -> skips COMPLETED steps and succeeds on step 2
        async def _healthy_override(step, _plan):
            return {"resumed": True}

        resumed = await resume_workflow(
            session, cust, wf.id, step_executor_override=_healthy_override
        )
        assert resumed.status == "COMPLETED"
        assert all(s.status == "COMPLETED" for s in resumed.steps)

    # Assistant workflow planning
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        ast_r = await client.post(
            "/api/v1/intelligence/assistant/chat",
            headers=headers,
            json={
                "message": "Build me a smart casual shopping list for under ₹15,000.",
                "context": {"page_context": "shop"},
                "history": [],
            },
        )
        assert ast_r.status_code == 200
        assert ast_r.json()["workflow"] is not None
        assert ast_r.json()["workflow"]["status"] == "AWAITING_APPROVAL"
