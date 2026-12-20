# AUREN — Milestone 7.2: Conversational Privacy & Isolation Architecture

## 1. Strict Data Exclusions
- **Never Stored in Sessions, Memory, Summaries, or LLM Context**:
  - Raw or encrypted customer measurements (`customer_measurement_profiles`, `order_measurement_snapshots`).
  - Passwords, JWTs, credentials, payment details, private order histories, or `recovery.db`.
- Deterministic sizing continues to run exclusively through `fit_service.py`.

## 2. Consent & Guest Isolation
- **Explicit Preference Consent**: `concierge_preferences` defaults to `consent_granted = False`. Authenticated customers must explicitly opt in via `PUT /api/v1/concierge/preferences` and can view, edit, disable, or delete (`DELETE /api/v1/concierge/preferences`) their saved preferences at any time.
- **Guest Ephemerality**: Guests (`401` on `/concierge/preferences`) never receive permanent preference profiles; guest sessions are bound to opaque `secrets.token_urlsafe(32)` `HttpOnly` tokens (`auren_concierge_session`) and expire after 24 hours.
- **Cross-Session Isolation**: Every `concierge_sessions` lookup filters strictly by `customer_id` or `guest_token`; foreign `session_id` requests never leak prior turns or memory.
