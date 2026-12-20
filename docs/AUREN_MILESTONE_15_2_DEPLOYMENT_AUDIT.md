# AUREN Milestone 15.2 — Deployment Architecture Audit

## 1. Audited Artifacts & Local Tooling

- `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `.env.example`, `.github/workflows/ci.yml`
- `backend/app/core/config.py`, `backend/app/commerce/database.py`, `backend/app/commerce/infra/redis_client.py`, `backend/app/commerce/infra/object_storage.py`
- `scripts/backup_commerce_db.sh`, `scripts/restore_commerce_db.sh`

## 2. Environment & Tooling Findings

| Dependency | Local Availability | Impact |
|---|---|---|
| `docker` / `docker compose` | **Not installed** | Local container build & Compose integration tests are **BLOCKED** locally; validated via CI workflow. |
| `trivy` | **Not installed** | Local container vulnerability scan is **BLOCKED**; added to `.github/workflows/ci.yml`. |
| `asyncpg` / `redis` Python pkgs | Missing from `requirements.txt` | Added `asyncpg` and `redis` to `backend/requirements.txt` for production container builds. |
| Cloud Credentials (GCP/AWS) | **Not present** | Live cloud staging deployment is **BLOCKED** pending explicit authorization & credentials. |

## 3. Network, Port & Secret Requirements

- Public entry points only: Frontend (`443` -> `3000`) and Backend API (`443` -> `8000`) behind TLS termination.
- PostgreSQL (`5432`) and Redis (`6379`/`6380`) must remain on private VPC/internal networks only.
- Required production secrets: `JWT_SECRET_KEY`, `AUREN_MEASUREMENT_KEY`, `COMMERCE_DATABASE_URL`, `REDIS_URL`, `S3_BUCKET_NAME`, `GEMINI_API_KEY`.
