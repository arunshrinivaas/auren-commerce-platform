"""AUREN Intelligence Core — Typed Pydantic v2 contracts and bounded autonomy definitions."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from enum import IntEnum
from typing import Any, Literal

from pydantic import BaseModel, Field


class AutonomyLevel(IntEnum):
    """Three-tier bounded autonomy execution levels."""

    ADVISORY = 1
    PREPARED_ACTION = 2
    CONSEQUENTIAL = 3


def canonical_payload_hash(payload: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 hash of a proposal payload."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class AgentCapability(BaseModel):
    """Declared capability and permission boundary for a registered agent."""

    agent_name: str = Field(..., min_length=2, max_length=80)
    description: str = Field(..., min_length=5, max_length=500)
    permitted_intents: tuple[str, ...]
    permitted_tools: tuple[str, ...]
    max_autonomy_level: AutonomyLevel = AutonomyLevel.ADVISORY
    default_timeout_seconds: float = Field(default=10.0, gt=0.0, le=30.0)


class AgentContext(BaseModel):
    """Validated execution context enforced by the TaskGateway."""

    customer_id: str | None = None
    session_id: str | None = None
    is_authenticated: bool = False
    customer_role: str = "GUEST"
    environment: str = "development"
    permitted_agents: tuple[str, ...] = ()
    permitted_tools: tuple[str, ...] = ()
    request_deadline_seconds: float = Field(default=10.0, gt=0.0, le=30.0)


class AgentTask(BaseModel):
    """Typed task submitted to the AUREN Intelligence orchestrator."""

    task_id: str
    query: str = Field(..., min_length=1, max_length=2000)
    intent: str | None = None
    requested_agent: str | None = None
    autonomy_level: AutonomyLevel = AutonomyLevel.ADVISORY
    idempotency_key: str | None = Field(default=None, max_length=128)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentActionProposal(BaseModel):
    """Typed Level 2 / Level 3 action proposal requiring explicit customer approval."""

    proposal_id: str
    trace_id: str
    customer_id: str
    action_type: str
    autonomy_level: AutonomyLevel
    payload: dict[str, Any]
    payload_hash: str
    idempotency_key: str
    status: Literal["PENDING", "APPROVED", "EXECUTED", "INVALIDATED", "REJECTED", "EXPIRED"] = "PENDING"
    expires_at: datetime
    created_at: datetime


class AgentApproval(BaseModel):
    """Explicit customer approval decision bound to a proposal's canonical payload hash."""

    approval_id: str
    proposal_id: str
    customer_id: str
    decision: Literal["APPROVED", "REJECTED"]
    bound_payload_hash: str
    notes: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentExecutionTrace(BaseModel):
    """Structured observability trace for every orchestrator and specialist execution."""

    trace_id: str
    task_id: str
    customer_id: str | None = None
    session_id: str | None = None
    agent_name: str
    intent: str
    autonomy_level: AutonomyLevel
    status: Literal["SUCCESS", "PARTIAL_FAILURE", "REJECTED", "TIMEOUT", "ERROR"]
    latency_ms: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tool_calls: list[str] = Field(default_factory=list)
    error_message: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentResult(BaseModel):
    """Structured response returned by the AUREN Intelligence orchestrator."""

    task_id: str
    trace: AgentExecutionTrace
    answer: str
    recommendations: list[dict[str, Any]] = Field(default_factory=list)
    proposals: list[AgentActionProposal] = Field(default_factory=list)
    partial_failure: bool = False
    warnings: list[str] = Field(default_factory=list)
