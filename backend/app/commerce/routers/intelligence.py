"""AUREN Intelligence Core API router (TaskGateway, Orchestrator, Proposals, Approvals)."""

from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.intelligence.assistant import (
    AssistantChatIn,
    AssistantChatOut,
    AssistantConfirmIn,
    AssistantConfirmOut,
    confirm_assistant_action,
    run_unified_assistant,
)
from app.commerce.intelligence.contracts import (
    AgentActionProposal,
    AgentApproval,
    AgentCapability,
    AgentResult,
    AgentTask,
    AutonomyLevel,
)
from app.commerce.intelligence.gateway import (
    CIRCUIT_BREAKER,
    GatewayConflictError,
    GatewayNotFoundError,
    GatewayPermissionError,
)
from app.commerce.intelligence.observability import METRICS_COLLECTOR
from app.commerce.intelligence.orchestrator import IntelligenceOrchestrator
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer, get_optional_customer

router = APIRouter(prefix="/intelligence", tags=["intelligence"])
_orchestrator = IntelligenceOrchestrator()


class IntelligenceTaskIn(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    intent: str | None = None
    requested_agent: str | None = None
    autonomy_level: AutonomyLevel = AutonomyLevel.ADVISORY
    session_id: str | None = None
    idempotency_key: str | None = Field(default=None, max_length=128)
    metadata: dict = Field(default_factory=dict)


class ProposalDecisionIn(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    expected_payload_hash: str | None = None
    notes: str = Field(default="", max_length=500)


class ProposalApprovalOut(BaseModel):
    proposal: AgentActionProposal
    approval: AgentApproval


@router.get("/capabilities", response_model=list[AgentCapability])
async def list_intelligence_capabilities() -> list[AgentCapability]:
    """Return registered AUREN Intelligence agents and their tool/autonomy boundaries."""
    return _orchestrator.registry.list_capabilities()


@router.get("/metrics")
async def get_intelligence_metrics() -> dict:
    """Return non-PII operational metrics and circuit breaker states."""
    snap = METRICS_COLLECTOR.snapshot()
    snap["circuit_breakers"] = CIRCUIT_BREAKER.states()
    return snap


@router.post("/tasks", response_model=AgentResult)
async def execute_intelligence_task(
    payload: IntelligenceTaskIn,
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> AgentResult:
    """Execute a bounded Intelligence task through the TaskGateway and Google ADK Orchestrator."""
    try:
        context = await _orchestrator.gateway.build_context(
            db, customer=customer, session_id=payload.session_id
        )
        task = AgentTask(
            task_id=str(uuid.uuid4()),
            query=payload.query,
            intent=payload.intent,
            requested_agent=payload.requested_agent,
            autonomy_level=payload.autonomy_level,
            idempotency_key=payload.idempotency_key,
            metadata=payload.metadata,
        )
        return await _orchestrator.execute_task(db, task=task, context=context)
    except GatewayPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except GatewayConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/assistant/chat", response_model=AssistantChatOut)
async def unified_assistant_chat(
    payload: AssistantChatIn,
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> AssistantChatOut:
    """Unified AUREN Assistant conversational orchestration endpoint."""
    return await run_unified_assistant(db, customer=customer, payload=payload)


@router.post("/assistant/confirm", response_model=AssistantConfirmOut)
async def unified_assistant_confirm(
    payload: AssistantConfirmIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> AssistantConfirmOut:
    """Confirm or reject an approval-required action proposed by AUREN Assistant."""
    try:
        return await confirm_assistant_action(db, customer=customer, payload=payload)
    except GatewayNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except GatewayPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except GatewayConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/proposals/{proposal_id}/approve", response_model=ProposalApprovalOut)
async def approve_proposal(
    proposal_id: str,
    payload: ProposalDecisionIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ProposalApprovalOut:
    """Record explicit customer approval or rejection bound to the proposal payload hash."""
    try:
        prop, appr = await _orchestrator.gateway.record_approval(
            db,
            proposal_id=proposal_id,
            customer_id=customer.id,
            decision=payload.decision,
            expected_payload_hash=payload.expected_payload_hash,
            notes=payload.notes,
        )
        return ProposalApprovalOut(proposal=prop, approval=appr)
    except GatewayNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except GatewayPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except GatewayConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/assistant/chat", response_model=AssistantChatOut)
async def unified_assistant_chat(
    payload: AssistantChatIn,
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> AssistantChatOut:
    """Unified AUREN Assistant conversational orchestration endpoint."""
    return await run_unified_assistant(db, customer=customer, payload=payload)


@router.post("/assistant/confirm", response_model=AssistantConfirmOut)
async def unified_assistant_confirm(
    payload: AssistantConfirmIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> AssistantConfirmOut:
    """Confirm or reject an approval-required action proposed by AUREN Assistant."""
    try:
        return await confirm_assistant_action(db, customer=customer, payload=payload)
    except GatewayNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except GatewayPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except GatewayConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/proposals/{proposal_id}/execute", response_model=AgentActionProposal)
async def execute_approved_proposal(
    proposal_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> AgentActionProposal:
    """Mark an approved proposal executed with duplicate-execution protection."""
    try:
        return await _orchestrator.gateway.mark_executed(
            db, proposal_id=proposal_id, customer_id=customer.id
        )
    except GatewayNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except GatewayPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except GatewayConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/assistant/chat", response_model=AssistantChatOut)
async def unified_assistant_chat(
    payload: AssistantChatIn,
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> AssistantChatOut:
    """Unified AUREN Assistant conversational orchestration endpoint."""
    return await run_unified_assistant(db, customer=customer, payload=payload)


@router.post("/assistant/confirm", response_model=AssistantConfirmOut)
async def unified_assistant_confirm(
    payload: AssistantConfirmIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> AssistantConfirmOut:
    """Confirm or reject an approval-required action proposed by AUREN Assistant."""
    try:
        return await confirm_assistant_action(db, customer=customer, payload=payload)
    except GatewayNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except GatewayPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except GatewayConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
