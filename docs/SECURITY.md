# Security Architecture

AUREN implements defense-in-depth across customer authentication, order privacy, encrypted body measurements, role-based curation, and service-to-service recovery boundaries.

## Key Security Controls

1. **Order Privacy Hardening (Milestone 16.1–16.2)**:
   - Authenticated order lookups (`GET /api/v1/orders/{order_number}`) enforce strict `customer_id` ownership.
   - Guest order lookups require a cryptographically random `guest_receipt_token` whose raw value is never persisted or logged and is validated using constant-time comparison (`hmac.compare_digest`).
   - Unauthorized and nonexistent orders return indistinguishable `404` responses to prevent order enumeration.
2. **AES-256-GCM Encrypted Measurements**:
   - Body measurements in `customer_measurement_profiles` are encrypted at rest using AES-256-GCM with `MEASUREMENT_ENCRYPTION_KEY`.
   - Raw measurements are never transmitted to external LLM providers.
3. **Consent & Privacy Enforcement**:
   - Digital Wardrobe private media, camera video capture, personalisation, and care notifications are gated behind explicit customer consent records (`customer_consents`).
   - Private wardrobe images are served only through ownership-verified endpoints.
4. **Role-Based Access & Service Auth**:
   - `CURATOR` / `ADMIN` roles gate product approval and inventory receiving.
   - `/api/v1/internal/recovery/*` enforces `RECON_SERVICE_TOKEN` + HMAC-SHA256 signatures with replay-window checks.
5. **Secret Hygiene**:
   - `.env`, `backend/.env`, SQLite database files, and backups are excluded via `.gitignore` and never committed to source control.
