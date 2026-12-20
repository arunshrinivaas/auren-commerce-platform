# AUREN — Milestone 15.3 Environment Audit

## 1. Local Tooling & Prerequisite Status

| Component | Status | Measured Version / Path | Notes |
|---|---|---|---|
| Docker Engine / Docker Compose | **UNAVAILABLE** | `docker not found` | No Docker Desktop, Colima, OrbStack, or Podman installed |
| MinIO / `mc` client | **UNAVAILABLE** | `minio not found`, `mc not found` | Cannot start a local MinIO container/daemon without Docker or `minio` binary |
| PostgreSQL (Homebrew) | **AVAILABLE** | `psql (PostgreSQL) 16.15 (Homebrew)` at `/opt/homebrew/bin/psql` (`pg_ctl`, `initdb`, `pg_dump`, `pg_restore` present) | Available for isolated local PostgreSQL 16 integration & backup/restore testing |
| Redis (Homebrew) | **AVAILABLE** | `Redis server v=8.12.0` at `/opt/homebrew/bin/redis-server` | Available for isolated local Redis 8 integration & recovery testing |
| Backend Python drivers (`asyncpg`, `redis`, `boto3`, `alembic`) | **NOT INSTALLED** in `backend/.venv` | Listed in `backend/requirements.txt` (`asyncpg`, `redis`), not yet installed in `.venv`; `boto3` not yet in `requirements.txt` | Need project-local `.venv` install for `asyncpg`, `redis`, `boto3` |

### Docker Installation Prerequisite (for Containerized Stack)
Because Docker is not installed on this machine and system-level software is not silently installed:
- **macOS (Homebrew Cask)**: `brew install --cask docker` (or `brew install colima docker docker-compose` for headless CLI runtime) and launch Docker Desktop / `colima start`.

## 2. Existing Infrastructure Code Audit

1. **`docker-compose.yml`**:
   - Defines `postgres:16-alpine`, `redis:7-alpine`, `backend`, `frontend`, `pgdata`, `redisdata`, `backend_uploads`, and `auren-internal` network.
   - **Gaps**: Missing `minio` service (`minio/minio`) and idempotent `minio-init` bucket setup (`minio/mc`); ports `8000:8000` and `3000:3000` are not bound to `127.0.0.1`; missing `restart: unless-stopped` policies; `backend` lacks `S3_*` environment variables.
2. **Database & Migrations (`backend/app/commerce/database.py`, `backend/app/commerce/migrations/runner.py`)**:
   - Uses a custom SQLite migration runner (`run_commerce_migrations`) when `_IS_SQLITE` is true, and `CommerceBase.metadata.create_all` for PostgreSQL.
   - **PostgreSQL Incompatibility Found (`backend/app/commerce/routers/health.py`)**: `/api/v1/ready` unconditionally queries `sqlite_master`, which fails on PostgreSQL (`UndefinedTableError`), causing `/api/v1/ready` to return `503`.
3. **Redis (`backend/app/commerce/infra/redis_client.py`)**:
   - Implements `RedisCacheClient` with `health_check()`, `get_json()`, `set_json()`, `delete()`, `check_rate_limit()`, and in-memory fallback when Redis is unreachable.
   - `health_check()` accurately reports `status: "degraded", mode: "in-memory-fallback"` when Redis is configured but unreachable.
4. **Object Storage (`backend/app/commerce/infra/object_storage.py`)**:
   - Implements local disk storage, MIME/size validation, customer-scoped key prefixes, and HMAC-signed URLs.
   - **Gap**: `save_private_object()` currently does not upload to S3/MinIO when `OBJECT_STORAGE_BACKEND=s3`, nor does it expose retrieval/deletion/bucket-ensure methods for S3-compatible storage.
5. **SQLite Development Workflow**:
   - Existing `commerce.db` and `recovery.db` are preserved untouched; SQLite mode remains the default when `COMMERCE_DATABASE_URL` starts with `sqlite`.
