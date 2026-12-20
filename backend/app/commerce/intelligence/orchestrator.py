"""Central Google ADK Orchestrator for AUREN Intelligence Core."""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from google.adk.agents import Agent as AdkAgent
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.intelligence.contracts import (
    AgentContext,
    AgentExecutionTrace,
    AgentResult,
    AgentTask,
    AutonomyLevel,
)
from app.commerce.intelligence.gateway import (
    GatewayError,
    GatewayPermissionError,
    GatewayTimeoutError,
    TaskGateway,
)
from app.commerce.intelligence.registry import AgentRegistry, build_default_registry
from app.commerce.models import AgentExecutionTraceModel
from app.commerce.rag.safety import detect_unsafe_intent
from app.commerce.rag.tools import (
    ProductSlugArgs,
    SearchProductsArgs,
    tool_get_product_fit_guidance,
    tool_search_products,
)

_FIT_RE = re.compile(r"\b(fit|size|sizing|chest|waist|measurements?)\b", re.I)
_COMPARE_RE = re.compile(r"\b(compare|versus|vs\.?)\b", re.I)
_PREPARE_CART_RE = re.compile(r"\b(add\s+to\s+bag|add\s+to\s+cart|prepare\s+cart)\b", re.I)

# Root Google ADK Agent definition for AUREN Intelligence
root_intelligence_agent = AdkAgent(
    name="auren_intelligence_orchestrator",
    model="gemini-2.5-flash",
    description="Central AUREN Intelligence orchestrator coordinating grounded discovery, fit guidance, and bounded action proposals.",
    instruction=(
        "Coordinate AUREN specialist capabilities within strict TaskGateway permissions. "
        "Never expose raw body measurements, never invent prices or stock, and require explicit "
        "customer approval for Level 2/3 state-changing proposals."
    ),
)


def classify_intent(task: AgentTask) -> str:
    if task.intent:
        return task.intent
    q = task.query.strip()
    if _PREPARE_CART_RE.search(q):
        return "prepare_cart"
    if _FIT_RE.search(q):
        return "fit_guidance"
    if _COMPARE_RE.search(q):
        return "product_comparison"
    return "advisory_discovery"


class IntelligenceOrchestrator:
    """Central bounded orchestrator backed by Google ADK and TaskGateway."""

    def __init__(self, registry: AgentRegistry | None = None) -> None:
        self.registry = registry or build_default_registry()
        self.gateway = TaskGateway(self.registry)
        self.adk_agent = root_intelligence_agent

    async def execute_task(
        self,
        session: AsyncSession,
        *,
        task: AgentTask,
        context: AgentContext,
    ) -> AgentResult:
        t0 = time.monotonic()
        intent = classify_intent(task)
        capability = (
            self.gateway.authorize_agent(context, task.requested_agent)
            if task.requested_agent
            else self.registry.resolve_for_intent(intent)
        )
        self.gateway.authorize_agent(context, capability.agent_name)

        unsafe_reason = detect_unsafe_intent(task.query)
        if unsafe_reason:
            raise GatewayPermissionError(unsafe_reason)

        self.gateway.authorize_autonomy(context, capability, task.autonomy_level)

        tool_calls: list[str] = []
        recommendations: list[dict[str, Any]] = []
        proposals = []
        warnings: list[str] = []
        partial_failure = False
        status_str = "SUCCESS"
        error_msg: str | None = None
        answer = ""

        trace_id = str(uuid.uuid4())

        try:
            async def _run_bounded() -> str:
                nonlocal partial_failure
                if intent == "fit_guidance" and task.metadata.get("slug"):
                    self.gateway.authorize_tool(context, capability, "get_fit_guidance")
                    tool_calls.append("get_fit_guidance")
                    fit_out = await tool_get_product_fit_guidance(
                        session, ProductSlugArgs(slug=str(task.metadata["slug"]))
                    )
                    if fit_out:
                        return f"Fit guidance for {fit_out['product_name']}: {fit_out.get('fit_classification') or 'Standard'}."
                    partial_failure = True
                    warnings.append("Requested product fit guide was not found.")
                    return "No fit guidance found for that product."

                self.gateway.authorize_tool(context, capability, "search_products")
                tool_calls.append("search_products")
                cards, _ = await tool_search_products(
                    session, SearchProductsArgs(query=task.query, limit=4)
                )
                for c in cards:
                    recommendations.append(c.model_dump())
                if cards:
                    names = ", ".join(c.name for c in cards[:3])
                    return f"Found {len(cards)} matching AUREN pieces: {names}."
                return "No matching AUREN pieces were found for that request."

            answer = await self.gateway.run_with_deadline(
                _run_bounded(),
                min(context.request_deadline_seconds, capability.default_timeout_seconds),
            )

            # Level 2 Prepared Action Proposal if requested
            if task.autonomy_level >= AutonomyLevel.PREPARED_ACTION and context.customer_id:
                proposal_payload = {
                    "intent": intent,
                    "query": task.query,
                    "recommended_slugs": [r["slug"] for r in recommendations[:3]],
                    "metadata": task.metadata,
                }
                idem = task.idempotency_key or f"task-{task.task_id}"
                # Persist trace first so FK trace_id exists
                latency_ms = int((time.monotonic() - t0) * 1000)
                await self._persist_trace(
                    session,
                    trace_id=trace_id,
                    task=task,
                    context=context,
                    agent_name=capability.agent_name,
                    intent=intent,
                    status="SUCCESS",
                    latency_ms=latency_ms,
                    tool_calls=tool_calls,
                    error_message=None,
                )
                prop = await self.gateway.create_proposal(
                    session,
                    trace_id=trace_id,
                    customer_id=context.customer_id,
                    action_type=intent,
                    autonomy_level=task.autonomy_level,
                    payload=proposal_payload,
                    idempotency_key=idem,
                )
                proposals.append(prop)
                trace_obj = AgentExecutionTrace(
                    trace_id=trace_id,
                    task_id=task.task_id,
                    customer_id=context.customer_id,
                    session_id=context.session_id,
                    agent_name=capability.agent_name,
                    intent=intent,
                    autonomy_level=task.autonomy_level,
                    status="SUCCESS",
                    latency_ms=latency_ms,
                    tool_calls=tool_calls,
                )
                return AgentResult(
                    task_id=task.task_id,
                    trace=trace_obj,
                    answer=answer,
                    recommendations=recommendations,
                    proposals=proposals,
                    partial_failure=partial_failure,
                    warnings=warnings,
                )

            if partial_failure:
                status_str = "PARTIAL_FAILURE"

        except GatewayTimeoutError as exc:
            status_str = "TIMEOUT"
            error_msg = str(exc)
            partial_failure = True
            warnings.append(error_msg)
            answer = "Request timed out within gateway deadline."
        except GatewayError:
            raise
        except Exception as exc:  # pragma: no cover - defensive partial failure boundary
            status_str = "PARTIAL_FAILURE"
            partial_failure = True
            error_msg = str(exc)
            warnings.append("Specialist execution encountered a partial failure.")
            answer = "Unable to complete full analysis; please refine your request."

        latency_ms = int((time.monotonic() - t0) * 1000)
        await self._persist_trace(
            session,
            trace_id=trace_id,
            task=task,
            context=context,
            agent_name=capability.agent_name,
            intent=intent,
            status=status_str,
            latency_ms=latency_ms,
            tool_calls=tool_calls,
            error_message=error_msg,
        )
        await session.commit()

        trace_obj = AgentExecutionTrace(
            trace_id=trace_id,
            task_id=task.task_id,
            customer_id=context.customer_id,
            session_id=context.session_id,
            agent_name=capability.agent_name,
            intent=intent,
            autonomy_level=task.autonomy_level,
            status=status_str,  # type: ignore[arg-type]
            latency_ms=latency_ms,
            tool_calls=tool_calls,
            error_message=error_msg,
            created_at=datetime.now(timezone.utc),
        )
        return AgentResult(
            task_id=task.task_id,
            trace=trace_obj,
            answer=answer,
            recommendations=recommendations,
            proposals=proposals,
            partial_failure=partial_failure,
            warnings=warnings,
        )

    @staticmethod
    async def _persist_trace(
        session: AsyncSession,
        *,
        trace_id: str,
        task: AgentTask,
        context: AgentContext,
        agent_name: str,
        intent: str,
        status: str,
        latency_ms: int,
        tool_calls: list[str],
        error_message: str | None,
    ) -> None:
        session.add(
            AgentExecutionTraceModel(
                id=trace_id,
                task_id=task.task_id,
                customer_id=context.customer_id,
                session_id=context.session_id,
                agent_name=agent_name,
                intent=intent,
                autonomy_level=int(task.autonomy_level),
                status=status,
                latency_ms=latency_ms,
                prompt_tokens=0,
                completion_tokens=0,
                tool_calls_json=json.dumps(tool_calls),
                error_message=error_message,
                created_at=datetime.now(timezone.utc),
            )
        )
        await session.flush()
