# AUREN Milestone 13.5 — Post-Purchase Care Privacy & Security Audit

## 1. Order & Reminder Ownership

- Every `/api/v1/intelligence/care/*` endpoint requires an authenticated `Customer` via `get_current_customer`.
- `GET /orders/{order_id}/items`, `GET /products/{product_id}?order_item_id=...`, and `POST /ask` with `order_item_id` enforce `Order.customer_id == customer.id` and return `404` on cross-customer access.
- `PATCH` and `DELETE /reminders/{reminder_id}` enforce `CareReminderModel.customer_id == customer.id` and return `404` on cross-customer access.

## 2. Explicit Consent for Reminders (`CARE_REMINDERS`)

- `CARE_REMINDERS` is registered in `ConsentTypeLiteral` (`backend/app/commerce/schemas/privacy.py`) and persisted in `CustomerConsent` + `ConsentAuditLog`.
- `POST /api/v1/intelligence/care/reminders` verifies active `CARE_REMINDERS` consent (`granted=True`, `revoked_at=None`) and rejects unconsented requests with `403 Forbidden`.
- Asking care questions (`POST /ask`) is strictly advisory (`AutonomyLevel.ADVISORY`) and never creates reminders automatically.

## 3. Idempotency & Provider Failure Safety

- Duplicate reminder creation with the same `(customer_id, idempotency_key)` returns the existing reminder without creating duplicates.
- Customer-supplied IANA timezones are validated via `zoneinfo.ZoneInfo` and normalized to UTC (`scheduled_at_utc`).
- `NotificationProvider` failures are caught cleanly, recording `delivery_status = "FAILED"` and `delivery_error` without crashing or leaking secrets.
