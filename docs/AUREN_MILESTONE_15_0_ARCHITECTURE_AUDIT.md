# AUREN Milestone 15.0 — Intelligence Stack Architecture Audit

## 1. Audited Stack (Milestones 13.0 – 14.5)

- **Orchestration & Gateway**: `registry.py`, `contracts.py`, `gateway.py`, `orchestrator.py`, `assistant.py`, `workflows.py`.
- **Specialists**: `wardrobe_service.py` (13.1), `stylist.py` (13.2), `visualizer.py` + `image_gen.py` (13.3), `fit_intel.py` (13.4), `care.py` (13.5).
- **Commerce & Personalisation**: `personalisation_service.py` (14.3), `commerce_intelligence_service.py` (14.4), `rag/` (6/7).
- **Health & Logging**: `routers/health.py`, `app/main.py`.

## 2. Identified Gaps & Hardening Priorities

1. **Readiness Check Drift (`routers/health.py`)**: `/api/v1/ready` checks only `013_concierge_memory`, missing migrations `014`–`022`. Must verify `022_autonomous_workflows`.
2. **Incomplete Capability Registry (`registry.py`)**: `personalisation_engine`, `commerce_intelligence`, and `commerce_workflows` are routed in `assistant.py` without explicit `AgentCapability` entries in `build_default_registry()`.
3. **Missing Resilience Primitives (`gateway.py`)**: `TaskGateway` has `run_with_deadline` but lacks exponential-backoff retry with jitter and a `ProviderCircuitBreaker` for external provider failure isolation.
4. **Structured Intelligence Observability**: No dedicated `auren.intelligence` JSON logger with PII/measurement redaction or operational metrics endpoint (`/api/v1/intelligence/metrics`).
5. **Expired Event Retention Purge**: `BehaviouralEventModel.expires_at` is filtered on read, but no explicit `purge_expired_behavioural_events` helper exists.
