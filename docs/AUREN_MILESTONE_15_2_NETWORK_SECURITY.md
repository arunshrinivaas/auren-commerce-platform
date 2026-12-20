# AUREN Milestone 15.2 — Network & Security Validation

## 1. Network Isolation

- `docker-compose.yml` places `postgres` and `redis` exclusively on `auren-internal` bridge network with zero host port mappings (`ports:` omitted on both).
- Only `backend:8000` and `frontend:3000` are exposed for ingress behind TLS termination.
- Frontend-to-backend communication uses `BACKEND_URL` (`http://backend:8000` inside container network) via Next.js BFF `/api/commerce/*`, keeping `auren_token` in an `HttpOnly` cookie.

## 2. Verified Security Controls

- HTTP security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Strict-Transport-Security` in production) **VERIFIED** via `test_security_headers_present`.
- Private media isolation & HMAC-signed URLs **VERIFIED** via `test_object_storage_validation_and_ownership`.
- Rate limiting & graceful Redis fallback **VERIFIED** via `test_redis_client_graceful_fallback_and_rate_limit`.
