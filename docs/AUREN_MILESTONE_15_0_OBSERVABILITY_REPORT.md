# AUREN Milestone 15.0 — Observability Report

## 1. Structured Intelligence Logging

- Module: `backend/app/commerce/intelligence/observability.py` (`auren.intelligence` logger).
- Captures: `ts`, `event`, `correlation_id`, `agent_name`, `status`, `latency_ms`, `response_mode`, `retry_count`, optional `workflow_id`, and `error_reason` (truncated to 240 chars).
- Sensitive fields (`chest_cm`, `waist_cm`, `token`, `secret`, `encrypted_payload`, `nonce`, etc.) are automatically redacted via `redact_sensitive_dict`.

## 2. Operational Metrics & Readiness

- `GET /api/v1/intelligence/metrics`: returns `total_executions`, `avg_latency_ms`, `retry_count_total`, `status_counts`, `agent_counts`, and live `circuit_breakers` states (`OPEN` / `CLOSED`).
- `GET /api/v1/ready`: updated to verify migration `022_autonomous_workflows`.
