# AUREN Milestone 15.1 — Infrastructure Audit

## 1. Audited Components

- **Configuration (`backend/app/core/config.py`)**: Fails closed in `ENVIRONMENT=production` if `JWT_SECRET_KEY` or `AUREN_MEASUREMENT_KEY` is missing. Currently lacks Redis URL, S3/object-storage endpoint/bucket, and DB pool settings.
- **Database (`backend/app/commerce/database.py`)**: Uses `sqlite+aiosqlite:///auren_commerce.db` with WAL, `busy_timeout=5000`, and `PRAGMA foreign_keys=ON`. The `@event.listens_for(..., "connect")` SQLite `PRAGMA` hook is unconditional and would error on PostgreSQL (`postgresql+asyncpg://`).
- **Migrations (`backend/app/commerce/migrations/runner.py`)**: 22 versioned migrations (`001`–`022`) targeting SQLite `sqlite3.Connection`.
- **Recovery Agent Separation**: `kafka_inspector.py`, `database_inspector.py`, `agent.py`, and `recovery.db` belong to the independent Recovery Agent and remain untouched.
- **Media Storage**: Private wardrobe & visualizer images are stored locally under `backend/uploads/`; public product imagery lives in `frontend/public/images/`.
- **Backup & Restore (`scripts/backup_commerce_db.sh`, `scripts/restore_commerce_db.sh`)**: Online `.backup` with `PRAGMA integrity_check` and `PRAGMA foreign_key_check` already implemented for SQLite.
- **Containers & CI**: No `Dockerfile`, `docker-compose.yml`, or `.github/workflows/ci.yml` present yet.

## 2. Production Blockers & Hardening Plan

1. **Dialect-Safe Engine (`database.py`)**: Guard SQLite `PRAGMA` listener to `sqlite` URLs only; configure `pool_pre_ping=True`, `pool_size`, and `max_overflow` for PostgreSQL.
2. **Redis Infrastructure (`infra/redis_client.py`)**: Optional Redis cache/rate-limit/short-lived lock abstraction with TTLs, TLS/auth support, and graceful in-memory fallback when Redis is unavailable.
3. **Object Storage Abstraction (`infra/object_storage.py`)**: Storage backend supporting `local` (dev/pilot) and `s3` (production signed URLs, MIME/size validation, private ACLs).
4. **Security & Headers**: Security headers middleware (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Strict-Transport-Security` in prod), `.env.example` with placeholders only.
5. **Docker, Compose & CI/CD**: Multi-stage non-root Dockerfiles for backend & frontend, `docker-compose.yml` (PostgreSQL, Redis, backend, frontend), and `.github/workflows/ci.yml`.
