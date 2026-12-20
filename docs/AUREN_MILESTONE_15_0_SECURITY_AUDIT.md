# AUREN Milestone 15.0 — Security & Privacy Hardening Audit

## 1. Hardened Controls Verified

- **Capability & Autonomy Allowlisting**: Every specialist (`personal_stylist`, `outfit_visualizer`, `fit_intelligence`, `post_purchase_care`, `personalisation_engine`, `commerce_intelligence`, `commerce_workflows`) is registered in `AgentRegistry` with explicit `permitted_tools` and `max_autonomy_level`.
- **Prompt Injection & Untrusted Content**: `detect_unsafe_intent` blocks prompt extraction, `recovery.db` probing, raw measurement exfiltration, and autonomous checkout; `sanitize_untrusted_text` strips control markers.
- **Approval Integrity**: `TaskGateway` and `commerce_workflows` bind approvals to `customer_id`, `payload_hash`, `expires_at`, and `AWAITING_APPROVAL`/`PENDING` state, rejecting tampered, expired, or replayed approvals with `409`.
- **Measurement & PII Isolation**: `redact_sensitive_dict` strips measurement keys (`chest_cm`, `waist_cm`, etc.), tokens, and secrets before structured logging.
- **Retention & Consent**: `purge_expired_behavioural_events` removes expired `BehaviouralEventModel` rows (`expires_at < now`).
