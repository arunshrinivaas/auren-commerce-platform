# AUREN Milestone 14.2 — Unified Assistant Privacy & Security Audit

## 1. Prompt Injection & Unsafe Intent Controls

- `run_unified_assistant` invokes `detect_unsafe_intent` before routing to any specialist.
- Requests attempting prompt extraction, `recovery.db` access, raw customer measurement disclosure, or autonomous order placement/checkout return `refused=True` with zero specialist executions.
- Retrieved catalogue product fields (`name`, `subtitle`) are sanitized with `sanitize_untrusted_text`.

## 2. Measurement & Customer Data Isolation

- Fit guidance delegates to `recommend_fit_intelligence`, which decrypts AES-256-GCM measurements only internally and strips raw numbers from `explanation`.
- `POST /api/v1/intelligence/assistant/confirm` requires authenticated `Customer` via `get_current_customer` and enforces `AgentActionProposalModel.customer_id == customer.id` + `payload_hash` verification via `TaskGateway.record_approval`.
- Cross-customer confirmation attempts return `403`/`404` without mutating state.

## 3. Bounded Autonomy & Auditability

- Read-only requests (`ADVISORY`) execute immediately within `TaskGateway.run_with_deadline`.
- State-changing requests (`SAVE_OUTFIT`, `CREATE_CARE_REMINDER`) create `AgentActionProposalModel` (`AutonomyLevel.PREPARED_ACTION`) and require explicit customer confirmation before persisting.
- Every turn writes a non-sensitive `AgentExecutionTraceModel` record (`agent_name="auren_intelligence_orchestrator"`).
