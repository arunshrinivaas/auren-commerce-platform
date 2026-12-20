# AUREN Milestone 14.5 — Autonomous Commerce Workflows Security Audit

## 1. Approval & Payload Binding

- Every workflow creates an `AgentActionProposalModel` (`AutonomyLevel.PREPARED_ACTION`) with a deterministic SHA-256 `payload_hash` and `expires_at` TTL.
- `POST /api/v1/workflows/{id}/approve` verifies:
  1. Customer ownership (`wf.customer_id == customer.id`, returning `403` on cross-customer access).
  2. State `AWAITING_APPROVAL` (rejecting replayed approvals on `COMPLETED`/`REJECTED`/`CANCELLED` workflows with `409`).
  3. Non-expired `expires_at` (transitioning expired workflows to `EXPIRED` and returning `409`).
  4. Exact `expected_payload_hash == wf.payload_hash` (returning `409` on tampered hashes).

## 2. Execution Safety & Commerce Boundaries

- **No Autonomous Checkout / Cart Mutations**: `SHOPPING_LIST` and `PERSONAL_SHOPPING` workflows save items to Wishlist `SavedCollection`s only; `Cart` and `Order` tables are never mutated.
- **Consent Enforcement**: `CARE_REMINDER_PLAN` delegates to `create_care_reminder`, enforcing `CARE_REMINDERS` consent and transitioning to `PARTIALLY_COMPLETED` if unconsented without retrying permission errors.
- **Step Idempotency & Resumability**: `resume_workflow` skips already `COMPLETED` steps and retries only `PENDING`/`FAILED` steps within bounded `max_retries` and `deadline_seconds`.
