# AUREN Milestone 14.5 — Autonomous Commerce Workflows Architecture

## 1. Workflow Lifecycle

`REQUESTED → PLANNED → AWAITING_APPROVAL → APPROVED → EXECUTING → COMPLETED`

Additional terminal/recoverable states: `REJECTED`, `CANCELLED`, `EXPIRED`, `FAILED`, `PARTIALLY_COMPLETED`.

## 2. Persistence (`022_autonomous_workflows`)

- `commerce_workflows`: stores `customer_id`, `workflow_type`, `status`, `goal_prompt`, `plan_summary`, `plan_payload_json`, `payload_hash`, `proposal_id` (FK `agent_action_proposals.id`), `idempotency_key`, `expires_at`, `max_retries`.
- `commerce_workflow_steps`: stores ordered steps (`step_index`, `step_key`, `title`, `requires_approval`, `status`, `attempts`, `result_json`, `error_message`).

## 3. Initial Workflows

1. `SHOPPING_LIST` — discovers budget-bounded compatible purchasable items, computes exact total, and saves to a named `SavedCollection` upon approval (never mutates Cart).
2. `OUTFIT_PLANNING` — inspects authorised Digital Wardrobe, generates outfit combinations & missing-item recommendations, and saves approved outfits.
3. `CARE_REMINDER_PLAN` — checks verified purchases & Rituals replenishment eligibility, and schedules consented `CARE_REMINDERS` upon approval.
4. `PERSONAL_SHOPPING` — combines preference profile, wardrobe context, and budget constraints to build a complete outfit, optionally visualises it, and saves approved items to Wishlist.
