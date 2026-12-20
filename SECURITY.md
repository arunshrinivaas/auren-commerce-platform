# Security Policy — AUREN

## Reporting a Vulnerability

Please do not open public GitHub issues for suspected security vulnerabilities. Report security issues privately to the repository owner with reproduction steps and affected endpoints or components.

## Implemented Security Controls

- **Authentication & RBAC:** JWT Bearer tokens + `HttpOnly` cookies, role-based access control (`CUSTOMER`, `CURATOR`, `ATELIER_STAFF`, `ADMIN`).
- **Measurement Encryption:** Customer body measurements are encrypted at rest using AES-256-GCM (`AUREN_MEASUREMENT_KEY`) with key versioning.
- **Order Privacy:** Authenticated order access enforces customer ownership; guest order lookup requires a cryptographically generated receipt token.
- **Service-to-Service Auth:** Internal recovery endpoints (`/api/v1/internal/recovery/*`) require constant-time verified `X-Service-Token` and `X-Idempotency-Key`.
- **PII Exclusion:** Outbox events published to Kafka exclude customer email, phone, and shipping address.
