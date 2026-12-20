# AUREN Milestone 15.0 — Target Intelligence Architecture

## 1. Consolidated Control Plane

```
Client / UnifiedAurenAssistant
  └── FastAPI BFF & Routers (/intelligence/*, /workflows/*, /personalisation/*, /commerce-intelligence/*)
        └── TaskGateway (Ownership, Allowlist, AutonomyLevel, Deadlines, Retries, CircuitBreaker)
              ├── Google ADK Root & Specialist Agents
              ├── Deterministic Domain Services (fit_service, personalisation_service, commerce_intelligence_service, care, wardrobe)
              ├── Persistent Workflow Engine (commerce_workflows + commerce_workflow_steps)
              └── Observability & Audit (auren.intelligence JSON logs, AgentExecutionTraceModel, AgentActionAuditLogModel, /intelligence/metrics)
```

## 2. Hardening Guarantees

- Every capability (`discovery_advisor`, `fit_advisor`, `personal_stylist`, `outfit_visualizer`, `fit_intelligence`, `post_purchase_care`, `personalisation_engine`, `commerce_intelligence`, `commerce_workflows`) is explicitly registered in `AgentRegistry`.
- All external/provider calls support `retry_with_backoff` (exponential backoff + jitter) and `ProviderCircuitBreaker`.
- `/api/v1/ready` verifies migration `022_autonomous_workflows`.
- `/api/v1/intelligence/metrics` exposes non-PII execution counts, latencies, and circuit-breaker states.
