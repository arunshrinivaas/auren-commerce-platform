"""Task/Context Gateway enforcing ownership, permissions, deadlines, idempotency, and bounded autonomy."""

from __future__ import annotations

import asyncio
import json
import random
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.intelligence.contracts import (
    AgentActionProposal,
    AgentApproval,
    AgentCapability,
    AgentContext,
    AutonomyLevel,
    canonical_payload_hash,
)
from app.commerce.intelligence.registry import AgentRegistry
from app.commerce.models import (
    AgentActionAuditLogModel,
    AgentActionProposalModel,
    AgentApprovalModel,
    ConciergeSession,
    Customer,
)
from app.core.config import get_settings

T = TypeVar("T")


class GatewayError(Exception):
    """Base TaskGateway error."""


class GatewayPermissionError(GatewayError):
    """Raised when customer ownership, role, agent, or tool permission fails."""


class GatewayNotFoundError(GatewayError):
    """Raised when a proposal or session does not exist."""


class GatewayConflictError(GatewayError):
    """Raised when a proposal is expired, invalidated, or already executed."""


class GatewayTimeoutError(GatewayError):
    """Raised when an agent task exceeds its request deadline."""


class GatewayCircuitOpenError(GatewayError):
    """Raised when a provider circuit breaker is open after repeated failures."""


class ProviderCircuitBreaker:
    """Lightweight per-provider circuit breaker for failure isolation."""

    def __init__(
        self, *, failure_threshold: int = 3, cooldown_seconds: float = 30.0
    ) -> None:
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._failures: dict[str, int] = {}
        self._opened_at: dict[str, float] = {}

    def is_open(self, key: str) -> bool:
        opened = self._opened_at.get(key)
        if opened is None:
            return False
        if (time.monotonic() - opened) >= self.cooldown_seconds:
            # Half-open: allow next probe
            del self._opened_at[key]
            self._failures[key] = 0
            return False
        return True

    def record_success(self, key: str) -> None:
        self._failures[key] = 0
        self._opened_at.pop(key, None)

    def record_failure(self, key: str) -> None:
        count = self._failures.get(key, 0) + 1
        self._failures[key] = count
        if count >= self.failure_threshold:
            self._opened_at[key] = time.monotonic()

    def states(self) -> dict[str, str]:
        all_keys = set(self._failures) | set(self._opened_at)
        return {
            k: ("OPEN" if self.is_open(k) else "CLOSED") for k in sorted(all_keys)
        }


CIRCUIT_BREAKER = ProviderCircuitBreaker()


async def retry_with_backoff(
    fn: Callable[[], Awaitable[T]],
    *,
    max_retries: int = 2,
    base_delay_seconds: float = 0.05,
    jitter_seconds: float = 0.02,
    circuit_key: str | None = None,
) -> tuple[T, int]:
    """Execute async callable with bounded exponential backoff, jitter, and circuit breaker."""
    if circuit_key and CIRCUIT_BREAKER.is_open(circuit_key):
        raise GatewayCircuitOpenError(
            f"Circuit breaker is open for '{circuit_key}'."
        )

    attempt = 0
    while True:
        try:
            res = await fn()
            if circuit_key:
                CIRCUIT_BREAKER.record_success(circuit_key)
            return res, attempt
        except Exception:
            if circuit_key:
                CIRCUIT_BREAKER.record_failure(circuit_key)
            if attempt >= max_retries:
                raise
            delay = base_delay_seconds * (2**attempt) + random.uniform(
                0.0, jitter_seconds
            )
            attempt += 1
            await asyncio.sleep(delay)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


class TaskGateway:
    """Central security, permission, deadline, and bounded-autonomy gateway."""

    def __init__(self, registry: AgentRegistry) -> None:
        self.registry = registry

    async def build_context(
        self,
        session: AsyncSession,
        *,
        customer: Customer | None,
        session_id: str | None = None,
        deadline_seconds: float = 10.0,
    ) -> AgentContext:
        if session_id and customer is not None:
            cs = await session.scalar(
                select(ConciergeSession).where(ConciergeSession.id == session_id)
            )
            if cs is not None and cs.customer_id is not None and cs.customer_id != customer.id:
                raise GatewayPermissionError("Session does not belong to authenticated customer.")

        all_caps = self.registry.list_capabilities()
        permitted_agents = tuple(c.agent_name for c in all_caps)
        permitted_tools = tuple(sorted({t for c in all_caps for t in c.permitted_tools}))
        settings = get_settings()

        return AgentContext(
            customer_id=customer.id if customer else None,
            session_id=session_id,
            is_authenticated=customer is not None,
            customer_role=customer.role if customer else "GUEST",
            environment=settings.environment,
            permitted_agents=permitted_agents,
            permitted_tools=permitted_tools,
            request_deadline_seconds=min(max(deadline_seconds, 0.5), 30.0),
        )

    def authorize_agent(self, context: AgentContext, agent_name: str) -> AgentCapability:
        if agent_name not in context.permitted_agents:
            raise GatewayPermissionError(f"Agent '{agent_name}' is not permitted in this context.")
        cap = self.registry.get(agent_name)
        if cap is None:
            raise GatewayPermissionError(f"Agent '{agent_name}' is not registered.")
        return cap

    def authorize_tool(
        self, context: AgentContext, capability: AgentCapability, tool_name: str
    ) -> None:
        if tool_name not in capability.permitted_tools or tool_name not in context.permitted_tools:
            raise GatewayPermissionError(
                f"Tool '{tool_name}' is not permitted for agent '{capability.agent_name}'."
            )

    def authorize_autonomy(
        self,
        context: AgentContext,
        capability: AgentCapability,
        requested_level: AutonomyLevel,
    ) -> None:
        if requested_level > capability.max_autonomy_level:
            raise GatewayPermissionError(
                f"Agent '{capability.agent_name}' cannot execute autonomy level {requested_level}."
            )
        if requested_level >= AutonomyLevel.PREPARED_ACTION and not context.is_authenticated:
            raise GatewayPermissionError(
                "Authentication is required for prepared or consequential action proposals."
            )

    async def run_with_deadline(
        self, coro: Awaitable[T], timeout_seconds: float
    ) -> T:
        try:
            return await asyncio.wait_for(coro, timeout=timeout_seconds)
        except asyncio.TimeoutError as exc:
            raise GatewayTimeoutError(
                f"Task exceeded gateway deadline of {timeout_seconds:.1f}s."
            ) from exc

    async def create_proposal(
        self,
        session: AsyncSession,
        *,
        trace_id: str,
        customer_id: str,
        action_type: str,
        autonomy_level: AutonomyLevel,
        payload: dict[str, Any],
        idempotency_key: str,
        ttl_minutes: int = 30,
    ) -> AgentActionProposal:
        if autonomy_level < AutonomyLevel.PREPARED_ACTION:
            raise GatewayPermissionError("Proposals require AutonomyLevel >= PREPARED_ACTION.")

        existing = await session.scalar(
            select(AgentActionProposalModel).where(
                AgentActionProposalModel.idempotency_key == idempotency_key
            )
        )
        if existing is not None:
            if existing.customer_id != customer_id:
                raise GatewayPermissionError("Idempotency key belongs to another customer.")
            return self._to_proposal(existing)

        now = _utcnow()
        expires_at = now + timedelta(minutes=ttl_minutes)
        payload_hash = canonical_payload_hash(payload)
        row = AgentActionProposalModel(
            id=str(uuid.uuid4()),
            trace_id=trace_id,
            customer_id=customer_id,
            action_type=action_type,
            autonomy_level=int(autonomy_level),
            payload_json=json.dumps(payload, sort_keys=True),
            payload_hash=payload_hash,
            idempotency_key=idempotency_key,
            status="PENDING",
            expires_at=expires_at,
            created_at=now,
            updated_at=now,
        )
        session.add(row)
        await session.flush()

        session.add(
            AgentActionAuditLogModel(
                id=str(uuid.uuid4()),
                proposal_id=row.id,
                customer_id=customer_id,
                actor_id=customer_id,
                action="PROPOSAL_CREATED",
                previous_status=None,
                new_status="PENDING",
                details_json=json.dumps({"action_type": action_type, "payload_hash": payload_hash}),
                created_at=now,
            )
        )
        await session.commit()
        await session.refresh(row)
        return self._to_proposal(row)

    async def record_approval(
        self,
        session: AsyncSession,
        *,
        proposal_id: str,
        customer_id: str,
        decision: str,
        expected_payload_hash: str | None = None,
        notes: str = "",
    ) -> tuple[AgentActionProposal, AgentApproval]:
        row = await session.scalar(
            select(AgentActionProposalModel).where(AgentActionProposalModel.id == proposal_id)
        )
        if row is None:
            raise GatewayNotFoundError("Action proposal not found.")
        if row.customer_id != customer_id:
            raise GatewayPermissionError("Cannot approve another customer's action proposal.")
        if row.status != "PENDING":
            raise GatewayConflictError(f"Proposal is already '{row.status}'.")

        now = _utcnow()
        if _ensure_utc(row.expires_at) < now:
            row.status = "EXPIRED"
            row.updated_at = now
            session.add(
                AgentActionAuditLogModel(
                    id=str(uuid.uuid4()),
                    proposal_id=row.id,
                    customer_id=customer_id,
                    actor_id=customer_id,
                    action="PROPOSAL_EXPIRED",
                    previous_status="PENDING",
                    new_status="EXPIRED",
                    details_json="{}",
                    created_at=now,
                )
            )
            await session.commit()
            raise GatewayConflictError("Action proposal has expired.")

        if expected_payload_hash and expected_payload_hash != row.payload_hash:
            row.status = "INVALIDATED"
            row.updated_at = now
            session.add(
                AgentActionAuditLogModel(
                    id=str(uuid.uuid4()),
                    proposal_id=row.id,
                    customer_id=customer_id,
                    actor_id=customer_id,
                    action="PROPOSAL_INVALIDATED_HASH_MISMATCH",
                    previous_status="PENDING",
                    new_status="INVALIDATED",
                    details_json=json.dumps({"expected": expected_payload_hash, "actual": row.payload_hash}),
                    created_at=now,
                )
            )
            await session.commit()
            raise GatewayConflictError("Proposal payload changed; approval invalidated.")

        clean_decision = "APPROVED" if decision.upper() == "APPROVED" else "REJECTED"
        approval_row = AgentApprovalModel(
            id=str(uuid.uuid4()),
            proposal_id=row.id,
            customer_id=customer_id,
            decision=clean_decision,
            bound_payload_hash=row.payload_hash,
            notes=notes.strip(),
            created_at=now,
        )
        session.add(approval_row)
        row.status = clean_decision
        row.updated_at = now
        session.add(
            AgentActionAuditLogModel(
                id=str(uuid.uuid4()),
                proposal_id=row.id,
                customer_id=customer_id,
                actor_id=customer_id,
                action=f"PROPOSAL_{clean_decision}",
                previous_status="PENDING",
                new_status=clean_decision,
                details_json=json.dumps({"bound_payload_hash": row.payload_hash}),
                created_at=now,
            )
        )
        await session.commit()
        await session.refresh(row)
        await session.refresh(approval_row)
        return (
            self._to_proposal(row),
            AgentApproval(
                approval_id=approval_row.id,
                proposal_id=approval_row.proposal_id,
                customer_id=approval_row.customer_id,
                decision=clean_decision,  # type: ignore[arg-type]
                bound_payload_hash=approval_row.bound_payload_hash,
                notes=approval_row.notes,
                created_at=approval_row.created_at,
            ),
        )

    async def mark_executed(
        self,
        session: AsyncSession,
        *,
        proposal_id: str,
        customer_id: str,
        live_payload: dict[str, Any] | None = None,
    ) -> AgentActionProposal:
        row = await session.scalar(
            select(AgentActionProposalModel).where(AgentActionProposalModel.id == proposal_id)
        )
        if row is None:
            raise GatewayNotFoundError("Action proposal not found.")
        if row.customer_id != customer_id:
            raise GatewayPermissionError("Cannot execute another customer's proposal.")
        if row.status == "EXECUTED":
            raise GatewayConflictError("Duplicate action execution rejected.")
        if row.status != "APPROVED":
            raise GatewayConflictError(f"Proposal must be APPROVED before execution (current: '{row.status}').")

        now = _utcnow()
        if live_payload is not None and canonical_payload_hash(live_payload) != row.payload_hash:
            row.status = "INVALIDATED"
            row.updated_at = now
            session.add(
                AgentActionAuditLogModel(
                    id=str(uuid.uuid4()),
                    proposal_id=row.id,
                    customer_id=customer_id,
                    actor_id=customer_id,
                    action="EXECUTION_INVALIDATED_DRIFT",
                    previous_status="APPROVED",
                    new_status="INVALIDATED",
                    details_json="{}",
                    created_at=now,
                )
            )
            await session.commit()
            raise GatewayConflictError("Consequential parameters changed since approval; proposal invalidated.")

        row.status = "EXECUTED"
        row.updated_at = now
        session.add(
            AgentActionAuditLogModel(
                id=str(uuid.uuid4()),
                proposal_id=row.id,
                customer_id=customer_id,
                actor_id=customer_id,
                action="PROPOSAL_EXECUTED",
                previous_status="APPROVED",
                new_status="EXECUTED",
                details_json="{}",
                created_at=now,
            )
        )
        await session.commit()
        await session.refresh(row)
        return self._to_proposal(row)

    @staticmethod
    def _to_proposal(row: AgentActionProposalModel) -> AgentActionProposal:
        return AgentActionProposal(
            proposal_id=row.id,
            trace_id=row.trace_id,
            customer_id=row.customer_id,
            action_type=row.action_type,
            autonomy_level=AutonomyLevel(row.autonomy_level),
            payload=json.loads(row.payload_json),
            payload_hash=row.payload_hash,
            idempotency_key=row.idempotency_key,
            status=row.status,  # type: ignore[arg-type]
            expires_at=row.expires_at,
            created_at=row.created_at,
        )
