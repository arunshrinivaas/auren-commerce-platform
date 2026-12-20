# AUREN Milestone 14.3 — Personalisation Privacy & Security Audit

## 1. Consent & Opt-Out Enforcement

- **Explicit Consent Types**: `PERSONALISATION` and `BEHAVIOURAL_PERSONALISATION` are registered in `ConsentTypeLiteral` (`backend/app/commerce/schemas/privacy.py`) and recorded with immutable `ConsentAuditLog` entries via `privacy_service.update_consent`.
- **Behavioural Event Guard**: `POST /api/v1/personalisation/events` checks `behavioural_consent` and returns `recorded=False` without persisting any event when consent is not granted.
- **Profile Reset & Data Deletion**: `POST /api/v1/personalisation/reset` clears all explicit preference fields and deletes all `BehaviouralEventModel` rows for `customer.id`.

## 2. Separation of Explicit vs. Inferred Signals

- `CustomerPersonalisationProfileModel` stores only customer-authored preferences. Inferred browsing, wishlist, and purchase signals never overwrite explicit preferences.
- `PersonalisedProductOut` returns `explicit_reasons` and `inferred_reasons` separately so both the UI and Unified Assistant explain recommendations transparently.

## 3. Measurement & Customer Isolation

- Personalisation checks only `has_fit_profile` (boolean existence) and never reads or exposes encrypted AES-256-GCM measurements.
- All preference, consent, event, and reset endpoints require an authenticated `Customer` via `get_current_customer` and scope queries strictly to `customer.id`.
