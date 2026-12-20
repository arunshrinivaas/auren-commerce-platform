# AUREN — Milestone 5: Production Readiness & Reliability Implementation

## 1. Targeted Fixes Implemented

### Database Reliability (`backend/app/commerce/database.py`)
- Enabled `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=5000`, `PRAGMA synchronous=NORMAL`, and `PRAGMA foreign_keys=ON` on every SQLite connection via SQLAlchemy's `connect` event listener.
- Added graceful SQLAlchemy engine disposal (`await engine.dispose()`) in FastAPI `lifespan` shutdown (`backend/app/main.py`).

### API Reliability & Observability (`backend/app/main.py`, `backend/app/commerce/routers/health.py`)
- **Correlation IDs & Structured Request Logs**: Added HTTP middleware reading/generating `X-Correlation-ID`, echoing it on responses, and emitting structured JSON logs (`event`, `correlation_id`, `method`, `path`, `status_code`, `duration_ms`) without logging request bodies, credentials, or measurements.
- **Structured Exception Handling**: Added `HTTPException`, `RequestValidationError`, and fallback `Exception` handlers including `correlation_id` while suppressing internal stack traces.
- **CORS Exposed Headers**: Exposed `X-Cart-Session`, `X-Wishlist-Session`, `X-Discovery-Session`, and `X-Correlation-ID`.
- **Readiness Endpoint**: Added `GET /api/v1/ready` verifying database connectivity (`SELECT 1`), migration currency (`011_recently_viewed_and_comparison` when `schema_migrations` exists), and environment configuration.

### Security & BFF Timeouts (`backend/app/core/rate_limit.py`, `backend/app/commerce/routers/account.py`, `frontend/app/api/commerce/[...path]/route.ts`)
- Added shared sliding-window rate limiter (`backend/app/core/rate_limit.py`) protecting `POST /api/v1/auth/login` (`30 req/60s` per IP) and `POST /api/v1/auth/register` (`20 req/60s` per IP), returning `429 Too Many Requests`.
- Added `AbortSignal.timeout(15000)` to the Next.js BFF proxy (`frontend/app/api/commerce/[...path]/route.ts`), returning `504 Gateway Timeout` if FastAPI stalls.

### Operational Tooling
- Created `backend/.env.example` and `frontend/.env.example` with zero real secrets.
- Created WAL-safe online backup and verified restore scripts: `scripts/backup_commerce_db.sh` and `scripts/restore_commerce_db.sh`.

## 2. Strategic Recommendations & Unresolved Risks
1. **PostgreSQL Migration (Before Multi-Worker / High-Concurrency Scaling)**: Move from SQLite to PostgreSQL (`asyncpg` + Alembic) before running multiple backend replicas.
2. **Distributed Rate Limiting**: Replace in-memory rate-limit buckets with Redis/edge WAF when scaling beyond 1 backend process.
3. **Payment Gateway Integration**: Checkout currently runs with simulated payment; integrate Razorpay/Stripe with webhook signature verification before accepting live customer payments.
4. **Pre-existing `e2e/product-variant.spec.ts` Failures**: Two pre-existing tests in `e2e/product-variant.spec.ts` failed during regression (`Fabric & Detail` tab selector and `product-gallery` visibility on one product); these were not introduced by Milestones 2–5 and remain documented for triage.
