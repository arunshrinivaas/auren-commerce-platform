# AUREN Milestone 13.5 — Post-Purchase Care Architecture

## 1. Overview

Milestone 13.5 delivers AUREN's **Post-Purchase Care Agent** (`post_purchase_care`), integrating authenticated customer orders (`Order`, `OrderItem`), verified product-care specifications (`Product.fabric_and_care`), the Milestone 13.0 Intelligence Gateway (`TaskGateway`), and customer-consented care reminders (`CARE_REMINDERS`).

## 2. Verified Care Data Audit

- **Verified Care (`BRAND_VERIFIED`)**: All 10 `APPROVED` core catalogue products carry verified material and care instructions in `Product.fabric_and_care` (e.g., `100% extra-fine merino wool. Hand wash cold, dry flat.`).
- **Missing / Pending Care (`UNVERIFIED`)**: Proposed/coming-soon products contain `Proposed specification (pending supplier & lab approval)...`. `parse_verified_product_care` detects this and sets `has_verified_care = False`, `verification_status = "UNVERIFIED"`, and returns honest fallback guidance advising customers to follow the garment's physical care label.
- **No Fabrication Guarantee**: Unlisted attributes (e.g., stain treatment or bleaching when absent from `fabric_and_care`) remain `None` and are never invented by the specialist.

## 3. Database & Models (Migration `020_post_purchase_care`)

- `care_history` (`CareHistoryModel`): records `VIEWED_CARE`, `ASKED_QUESTION`, and `REMINDER_CREATED` interactions with `order_id`, `order_item_id`, `product_id`, `verification_status`, `source_reference`, and `trace_id`.
- `care_reminders` (`CareReminderModel`): stores customer-consented reminders with `scheduled_at_utc`, IANA `timezone`, `is_enabled`, `delivery_status` (`SCHEDULED`, `SENT`, `FAILED`, `DISABLED`), `delivery_error`, and unique `(customer_id, idempotency_key)`.

## 4. API & Frontend

- **Router**: `backend/app/commerce/routers/care.py` mounted at `/api/v1/intelligence/care` (`/orders`, `/orders/{order_id}/items`, `/products/{product_id}`, `/ask`, `/history`, `/reminders`, `PATCH/DELETE /reminders/{reminder_id}`).
- **Frontend**: `frontend/components/intelligence/PostPurchaseCareWorkspace.tsx`, `frontend/app/intelligence/care/page.tsx` (`/intelligence/care`), and `Footer.tsx` (`Garment Care`).
