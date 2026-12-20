"""Pydantic v2 schemas for Milestone 14.5 Autonomous Commerce Workflows."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

WorkflowTypeLiteral = Literal[
    "SHOPPING_LIST",
    "OUTFIT_PLANNING",
    "CARE_REMINDER_PLAN",
    "PERSONAL_SHOPPING",
]


class WorkflowCreateIn(BaseModel):
    workflow_type: WorkflowTypeLiteral
    goal_prompt: str = Field(..., min_length=2, max_length=1000)
    budget_max_inr: int | None = Field(default=None, ge=0)
    occasion: str | None = Field(default=None, max_length=100)
    product_id: str | None = Field(default=None, max_length=64)
    collection_name: str | None = Field(default=None, max_length=120)
    scheduled_for: datetime | None = None
    timezone: str = Field(default="Asia/Kolkata", max_length=64)
    idempotency_key: str | None = Field(default=None, max_length=128)
    ttl_minutes: int = Field(default=30, ge=1, le=1440)


class WorkflowApproveIn(BaseModel):
    expected_payload_hash: str = Field(..., min_length=8, max_length=128)
    notes: str = Field(default="", max_length=500)


class WorkflowRejectIn(BaseModel):
    notes: str = Field(default="", max_length=500)


class WorkflowStepOut(BaseModel):
    id: str
    step_index: int
    step_key: str
    title: str
    requires_approval: bool
    status: str
    attempts: int
    result: dict[str, Any] | None = None
    error_message: str | None = None


class WorkflowOut(BaseModel):
    id: str
    workflow_type: str
    status: str
    goal_prompt: str
    plan_summary: str
    plan_payload: dict[str, Any] = Field(default_factory=dict)
    payload_hash: str
    proposal_id: str | None = None
    expires_at: datetime
    error_message: str | None = None
    steps: list[WorkflowStepOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
