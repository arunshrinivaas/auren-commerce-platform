# AUREN Milestone 15.1 — Application Security Audit

## 1. Secret Management & Fail-Closed Production Config

- `backend/app/core/config.py`: enforces non-empty `JWT_SECRET_KEY` and `AUREN_MEASUREMENT_KEY` (validated 32-byte base64 AES-256-GCM key) when `ENVIRONMENT=production`.
- Root `.env.example` contains placeholders only; no secrets or private keys are committed.

## 2. HTTP Security Headers & Transport

- `backend/app/main.py` sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Strict-Transport-Security: max-age=31536000; includeSubDomains` (production).
- Non-root container users (`auren` in `backend/Dockerfile`, `nextjs` in `frontend/Dockerfile`).

## 3. Storage & Rate-Limit Controls

- `ObjectStorageService` enforces MIME allowlist (`image/jpeg`, `image/png`, `image/webp`), 10 MB max size, path-traversal prevention, and HMAC-signed customer-scoped URLs.
- `RedisCacheClient` provides distributed rate limiting with graceful in-memory fallback.
