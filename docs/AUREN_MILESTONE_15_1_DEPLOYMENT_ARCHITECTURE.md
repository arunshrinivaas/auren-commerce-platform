# AUREN Milestone 15.1 — Deployment Architecture

## 1. Container Topology (`docker-compose.yml`)

- **`postgres` (PostgreSQL 16 Alpine)**: Persistent `pgdata` volume, internal network only, `pg_isready` healthcheck.
- **`redis` (Redis 7 Alpine)**: Internal network only, `redis-cli ping` healthcheck, TTL-bounded cache & rate-limit state.
- **`backend` (`backend/Dockerfile`)**: Multi-stage Python 3.12 slim image, non-root `auren` user, configurable `UVICORN_WORKERS`, `/api/v1/health` healthcheck, graceful SIGTERM shutdown.
- **`frontend` (`frontend/Dockerfile`)**: Multi-stage Node 20 Alpine image, non-root `nextjs` user, standalone Next.js production server, `BACKEND_URL` / `NEXT_PUBLIC_API_URL` configured via environment.

## 2. CI/CD Pipeline (`.github/workflows/ci.yml`)

Runs on PRs and `main` pushes (no automatic production deploy):
1. Backend dependency install + `pytest -q` + migration verification.
2. Frontend `npm ci` + `npx tsc --noEmit` + `npm run lint` + `npm run build`.
3. Docker build validation (`docker compose config`).
