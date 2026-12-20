# AUREN — Milestone 15.3 Infrastructure Integration Architecture

## 1. Docker Compose Stack (`docker-compose.yml`)

| Service | Pinned Image | Internal Port | Host Binding | Health Check |
|---|---|---|---|---|
| `postgres` | `postgres:16.4-alpine` | `5432` | Internal only (`auren-internal`) | `pg_isready` |
| `redis` | `redis:7.4-alpine` | `6379` | Internal only (`auren-internal`) | `redis-cli ping` |
| `minio` | `minio/minio:RELEASE.2024-11-07T00-52-20Z` | `9000`, `9001` | `127.0.0.1:9001:9001` (console) | `/minio/health/live` |
| `minio-init` | `minio/mc:RELEASE.2024-11-17T19-35-25Z` | — | One-shot init | `mc mb --ignore-existing` + `mc anonymous set none` |
| `backend` | `./backend/Dockerfile` (`python:3.12-slim`) | `8000` | `127.0.0.1:8000:8000` | `/api/v1/health` |
| `frontend` | `./frontend/Dockerfile` (`node:20-alpine`) | `3000` | `127.0.0.1:3000:3000` | `http://127.0.0.1:3000/` |

## 2. Application Infrastructure Integrations

- **PostgreSQL (`backend/app/commerce/database.py`, `backend/app/commerce/routers/health.py`)**:
  - Uses `postgresql+asyncpg://` with `pool_pre_ping=True`, `pool_size=10`, `max_overflow=20`, `pool_recycle=1800`.
  - Fixed `/api/v1/ready` to branch by SQLAlchemy dialect (`sqlite` vs `postgresql`), using `to_regclass('public.schema_migrations')` / `to_regclass('public.products')` on PostgreSQL instead of `sqlite_master`.
  - SQLite mode (`COMMERCE_DATABASE_URL=sqlite+aiosqlite:///...`) remains fully intact for local development.
- **Redis (`backend/app/commerce/infra/redis_client.py`)**:
  - Connects via `redis.asyncio` (`REDIS_URL`), supports JSON TTL caching, cache invalidation, and rate limiting.
  - Falls back to in-memory structures on connection failure while explicitly reporting `status: "degraded"` in `health_check()`, causing `/api/v1/ready` to return `503` when `REDIS_URL` is configured but unreachable.
- **Object Storage (`backend/app/commerce/infra/object_storage.py`)**:
  - Supports both `local` disk and `s3` (AWS S3 / MinIO via `boto3` with `S3_ENDPOINT_URL`, `S3_BUCKET_NAME`, `S3_REGION`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`).
  - Enforces MIME allowlist (`image/jpeg`, `image/png`, `image/webp`), `10 MB` max size, customer-scoped key prefixes (`private/customers/{customer_id}/...`), and HMAC-SHA256 expiring signed access URLs.
