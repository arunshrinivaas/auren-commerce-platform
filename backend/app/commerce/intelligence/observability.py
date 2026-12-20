"""Structured JSON observability, PII redaction, and operational metrics for AUREN Intelligence."""

from __future__ import annotations

import json
import logging
import re
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

_LOGGER = logging.getLogger("auren.intelligence")

_SENSITIVE_KEY_RE = re.compile(
    r"(chest_cm|waist_cm|hip_cm|shoulder_cm|sleeve_cm|inseam_cm|foot_length_cm|"
    r"password|token|secret|authorization|credit_card|cvv|encrypted_payload|nonce)",
    re.I,
)


def redact_sensitive_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Strip sensitive measurement, auth, and payment fields before logging."""
    cleaned: dict[str, Any] = {}
    for k, v in data.items():
        if _SENSITIVE_KEY_RE.search(k):
            cleaned[k] = "[REDACTED]"
        elif isinstance(v, dict):
            cleaned[k] = redact_sensitive_dict(v)
        else:
            cleaned[k] = v
    return cleaned


class IntelligenceMetricsCollector:
    """In-process operational metrics collector (non-PII)."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.total_executions = 0
        self.status_counts: dict[str, int] = defaultdict(int)
        self.agent_counts: dict[str, int] = defaultdict(int)
        self.total_latency_ms = 0
        self.retry_count_total = 0

    def record(
        self,
        *,
        agent_name: str,
        status: str,
        latency_ms: int,
        retry_count: int = 0,
    ) -> None:
        self.total_executions += 1
        self.status_counts[status] += 1
        self.agent_counts[agent_name] += 1
        self.total_latency_ms += max(0, latency_ms)
        self.retry_count_total += max(0, retry_count)

    def snapshot(self) -> dict[str, Any]:
        avg_ms = (
            round(self.total_latency_ms / self.total_executions, 2)
            if self.total_executions > 0
            else 0.0
        )
        return {
            "total_executions": self.total_executions,
            "avg_latency_ms": avg_ms,
            "retry_count_total": self.retry_count_total,
            "status_counts": dict(self.status_counts),
            "agent_counts": dict(self.agent_counts),
        }


METRICS_COLLECTOR = IntelligenceMetricsCollector()


def log_intelligence_event(
    event: str,
    *,
    correlation_id: str,
    agent_name: str,
    status: str,
    latency_ms: int,
    workflow_id: str | None = None,
    response_mode: str = "DETERMINISTIC",
    retry_count: int = 0,
    error_reason: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    """Emit a structured JSON log line (never including raw prompts or measurements)."""
    METRICS_COLLECTOR.record(
        agent_name=agent_name,
        status=status,
        latency_ms=latency_ms,
        retry_count=retry_count,
    )
    payload: dict[str, Any] = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "correlation_id": correlation_id,
        "agent_name": agent_name,
        "status": status,
        "latency_ms": latency_ms,
        "response_mode": response_mode,
        "retry_count": retry_count,
    }
    if workflow_id:
        payload["workflow_id"] = workflow_id
    if error_reason:
        payload["error_reason"] = error_reason[:240]
    if extra:
        payload["extra"] = redact_sensitive_dict(extra)
    _LOGGER.info(json.dumps(payload, sort_keys=True))
