"""Milestone 13.0 tests: Intelligence Core, Google ADK Orchestrator, TaskGateway & Bounded Autonomy."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.commerce.database import AsyncSessionLocal
from app.commerce.intelligence.contracts import AgentTask, AutonomyLevel
from app.commerce.intelligence.gateway import (
    GatewayConflictError,
    GatewayPermissionError,
    GatewayTimeoutError,
)
from app.commerce.intelligence.orchestrator import IntelligenceOrchestrator
from app.commerce.models import (
    AgentActionAuditLogModel,
    AgentActionProposalModel,
    Customer,
)
from app.main import app


async def _ensure_test_customer(email: str) -> Customer:
    async with AsyncSessionLocal() as session:
        existing = await session.scalar(select(Customer).where(Customer.email == email))
        if existing is not None:
            return existing
        now = datetime.now(timezone.utc)
        c = Customer(
            id=str(uuid.uuid4()),
            email=email,
            first_name="Intel",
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
        return c


@pytest.mark.asyncio
async def test_capabilities_endpoint_and_adk_orchestrator() -> None:
    orch = IntelligenceOrchestrator()
    assert orch.adk_agent.name == "auren_intelligence_orchestrator"

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/intelligence/capabilities")
        assert resp.status_code == 200
        names = {item["agent_name"] for item in resp.json()}
        assert "auren_intelligence_orchestrator" in names
        assert "discovery_advisor" in names
        assert "fit_advisor" in names

        # Level 1 advisory task works for guest
        task_resp = await client.post(
            "/api/v1/intelligence/tasks",
            json={"query": "overshirt", "autonomy_level": 1},
        )
        assert task_resp.status_code == 200
        body = task_resp.json()
        assert body["trace"]["status"] == "SUCCESS"
        assert body["trace"]["autonomy_level"] == 1
        assert len(body["recommendations"]) >= 1

        # Level 2 prepared action rejected for unauthenticated guest
        guest_l2 = await client.post(
            "/api/v1/intelligence/tasks",
            json={"query": "add overshirt to bag", "autonomy_level": 2},
        )
        assert guest_l2.status_code == 403


@pytest.mark.asyncio
async def test_gateway_permissions_timeouts_and_bounded_autonomy() -> None:
    orch = IntelligenceOrchestrator()
    cust1 = await _ensure_test_customer("intel-c1@example.com")
    cust2 = await _ensure_test_customer("intel-c2@example.com")

    async with AsyncSessionLocal() as session:
        ctx1 = await orch.gateway.build_context(session, customer=cust1)

        # Tool permission enforcement
        fit_cap = orch.gateway.authorize_agent(ctx1, "fit_advisor")
        with pytest.raises(GatewayPermissionError):
            orch.gateway.authorize_tool(ctx1, fit_cap, "search_products")

        # Level 2 exceeds discovery_advisor max autonomy level (ADVISORY=1)
        with pytest.raises(GatewayPermissionError):
            await orch.execute_task(
                session,
                task=AgentTask(
                    task_id=str(uuid.uuid4()),
                    query="overshirt",
                    requested_agent="discovery_advisor",
                    autonomy_level=AutonomyLevel.PREPARED_ACTION,
                ),
                context=ctx1,
            )

        # Deadline timeout enforcement
        async def _slow() -> None:
            await asyncio.sleep(0.3)

        with pytest.raises(GatewayTimeoutError):
            await orch.gateway.run_with_deadline(_slow(), 0.02)

        # Level 2 proposal creation with idempotency
        idem = f"idem-{uuid.uuid4()}"
        res = await orch.execute_task(
            session,
            task=AgentTask(
                task_id=str(uuid.uuid4()),
                query="prepare cart for boxy poplin overshirt",
                intent="prepare_cart",
                autonomy_level=AutonomyLevel.PREPARED_ACTION,
                idempotency_key=idem,
            ),
            context=ctx1,
        )
        assert len(res.proposals) == 1
        prop = res.proposals[0]
        assert prop.status == "PENDING"

        # Re-creating with same idempotency_key returns same proposal
        dup_prop = await orch.gateway.create_proposal(
            session,
            trace_id=res.trace.trace_id,
            customer_id=cust1.id,
            action_type="prepare_cart",
            autonomy_level=AutonomyLevel.PREPARED_ACTION,
            payload=prop.payload,
            idempotency_key=idem,
        )
        assert dup_prop.proposal_id == prop.proposal_id

        # Cross-customer approval rejected
        with pytest.raises(GatewayPermissionError):
            await orch.gateway.record_approval(
                session,
                proposal_id=prop.proposal_id,
                customer_id=cust2.id,
                decision="APPROVED",
            )

        # Hash mismatch invalidates proposal
        with pytest.raises(GatewayConflictError, match="invalidated"):
            await orch.gateway.record_approval(
                session,
                proposal_id=prop.proposal_id,
                customer_id=cust1.id,
                decision="APPROVED",
                expected_payload_hash="deadbeef" * 8,
            )

        # Fresh proposal -> approve -> execute -> duplicate execute rejected
        prop2 = await orch.gateway.create_proposal(
            session,
            trace_id=res.trace.trace_id,
            customer_id=cust1.id,
            action_type="prepare_cart",
            autonomy_level=AutonomyLevel.PREPARED_ACTION,
            payload={"slug": "boxy-poplin-overshirt", "qty": 1},
            idempotency_key=f"idem2-{uuid.uuid4()}",
        )
        approved_prop, appr = await orch.gateway.record_approval(
            session,
            proposal_id=prop2.proposal_id,
            customer_id=cust1.id,
            decision="APPROVED",
            expected_payload_hash=prop2.payload_hash,
        )
        assert approved_prop.status == "APPROVED"
        assert appr.bound_payload_hash == prop2.payload_hash

        executed = await orch.gateway.mark_executed(
            session,
            proposal_id=prop2.proposal_id,
            customer_id=cust1.id,
            live_payload={"slug": "boxy-poplin-overshirt", "qty": 1},
        )
        assert executed.status == "EXECUTED"

        with pytest.raises(GatewayConflictError, match="Duplicate"):
            await orch.gateway.mark_executed(
                session, proposal_id=prop2.proposal_id, customer_id=cust1.id
            )

        # Expired proposal rejected
        prop3 = await orch.gateway.create_proposal(
            session,
            trace_id=res.trace.trace_id,
            customer_id=cust1.id,
            action_type="prepare_cart",
            autonomy_level=AutonomyLevel.PREPARED_ACTION,
            payload={"slug": "boxy-poplin-overshirt", "qty": 2},
            idempotency_key=f"idem3-{uuid.uuid4()}",
        )
        row3 = await session.scalar(
            select(AgentActionProposalModel).where(AgentActionProposalModel.id == prop3.proposal_id)
        )
        assert row3 is not None
        row3.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        await session.commit()

        with pytest.raises(GatewayConflictError, match="expired"):
            await orch.gateway.record_approval(
                session,
                proposal_id=prop3.proposal_id,
                customer_id=cust1.id,
                decision="APPROVED",
            )

        # Verify audit logs were written
        audit_cnt = (
            await session.scalars(
                select(AgentActionAuditLogModel).where(
                    AgentActionAuditLogModel.proposal_id == prop2.proposal_id
                )
            )
        ).all()
        assert len(audit_cnt) >= 3
