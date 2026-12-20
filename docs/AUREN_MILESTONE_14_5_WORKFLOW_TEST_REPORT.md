# AUREN Milestone 14.5 — Workflow Test Report

## 1. Covered Scenarios

Automated coverage in `backend/tests/test_autonomous_workflows_m14_5.py` and `frontend/e2e/autonomous-workflows.spec.ts`:
- Workflow creation and `idempotency_key` deduplication (`SHOPPING_LIST`, `OUTFIT_PLANNING`, `CARE_REMINDER_PLAN`, `PERSONAL_SHOPPING`).
- Cross-customer ownership isolation (`403`).
- Payload hash mismatch rejection (`409`), expired approval rejection (`409`), and replay protection (`409`).
- Cart isolation (verifying `item_count == 0` after `SHOPPING_LIST` execution).
- Cancellation (`CANCELLED`) and `CARE_REMINDERS` consent enforcement (`PARTIALLY_COMPLETED`).
- Step-level retry (`attempts == 3`), partial failure (`PARTIALLY_COMPLETED`), and safe resumability (`resume_workflow` -> `COMPLETED`).
- Unified Assistant multi-step workflow planning (`"Build me a smart casual shopping list for under ₹15,000."`).
- End-to-end `/account` workflow plan → approve → execute UI and mobile `390×844` zero-overflow check.
