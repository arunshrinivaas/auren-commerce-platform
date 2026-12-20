# AUREN — Milestone 5: Production Readiness & Reliability Audit

## 1. Executive Risk Classification

| Area | Finding | Severity | Status |
|---|---|---|---|
| **SQLite Journal Mode** | `auren_commerce.db` currently runs in `journal_mode=delete` instead of `WAL`, causing readers and writers to block each other under concurrent traffic. | **High** | Targeted Fix |
| **Auth Rate Limiting** | `/api/v1/auth/login` and `/api/v1/auth/register` have no brute-force / credential-stuffing rate limit. | **High** | Targeted Fix |
| **CORS Exposed Headers** | `main.py` only exposes `X-Cart-Session`, omitting `X-Wishlist-Session`, `X-Discovery-Session`, and `X-Correlation-ID`. | **Medium** | Targeted Fix |
| **BFF Proxy Timeout** | `frontend/app/api/commerce/[...path]/route.ts` uses `fetch` without an `AbortSignal.timeout`, risking hung Next.js workers if FastAPI stalls. | **Medium** | Targeted Fix |
| **Observability & Correlation** | No `X-Correlation-ID` middleware, no structured JSON request logs, and no `/api/v1/ready` readiness endpoint checking migrations & keys. | **Medium** | Targeted Fix |
| **Graceful Shutdown** | FastAPI `lifespan` does not explicitly dispose SQLAlchemy `engine` on shutdown. | **Low** | Targeted Fix |
| **Ops & Env Templates** | No `.env.example`, no backup/restore scripts, and no documented operational runbook. | **Medium** | Targeted Fix |
| **SQLite Single-Writer Ceiling** | SQLite cannot scale horizontally across multiple backend replicas (`>1` uvicorn worker with heavy writes). | **Strategic** | Documented (PostgreSQL migration path) |

## 2. Database Reliability Assessment
- **Current Configuration**: `sqlite+aiosqlite:///./auren_commerce.db` (`backend/app/commerce/database.py`), `PRAGMA foreign_keys=ON` on connect, `PRAGMA busy_timeout=5000`, `journal_mode=delete`.
- **Migrations**: Versioned `001` through `011` in `backend/app/commerce/migrations/runner.py`, executed before ORM `create_all()`, wrapped in `BEGIN IMMEDIATE ... COMMIT` and verified with `PRAGMA foreign_key_check` and `PRAGMA integrity_check`.
- **WAL Suitability**: Enabling `PRAGMA journal_mode=WAL`, `PRAGMA synchronous=NORMAL`, and `PRAGMA busy_timeout=5000` on SQLite connections allows concurrent readers alongside a single writer, ideal for local/single-node pilot deployments.
- **PostgreSQL Migration Assessment**: Required before multi-instance horizontal scaling or high concurrent write load (e.g., flash drops). SQLAlchemy async models are already portable except SQLite partial unique indexes (`sqlite_where=...` -> `postgresql_where=...`) and raw `sqlite3` migration runner (recommend Alembic + `asyncpg` when migrating).

## 3. Security & Privacy Review
- **Auth & Sessions**: Passwords hashed with Argon2 (`app/core/security.py`). JWT stored strictly in `HttpOnly`, `SameSite=Lax`, `Secure` (in prod) cookie `auren_token` via Next.js BFF (`frontend/app/api/commerce/[...path]/route.ts`).
- **Guest Tokens**: Cart, Wishlist, and Discovery guest sessions use `HttpOnly` cookies and `secrets.token_urlsafe(32)` opaque tokens with format validation (`24-128` URL-safe chars).
- **Encryption**: Customer measurements use AES-256-GCM with AAD binding, key versioning, and production fail-closed checks (`AUREN_MEASUREMENT_KEY`, `JWT_SECRET_KEY` required when `ENVIRONMENT=production`).
- **Remaining Risks**:
  - In-memory sliding-window rate limiting resets on process restart and does not share state across multiple workers (acceptable for single-process pilot; move to Redis/edge WAF for multi-worker prod).
  - No CSRF double-submit token on state-changing BFF routes beyond `SameSite=Lax` + CORS origin restriction (acceptable for same-origin BFF; add CSRF header check if cross-origin subdomains are introduced).
  - Real payment gateway (Razorpay/Stripe) is not yet integrated (checkout uses simulated payment).

## 4. Measured Performance Baseline (Local Live Server)
Measured 15 requests/endpoint against `http://127.0.0.1:8000`:
- `GET /api/v1/health`: `p50=1.2ms`, `p95=100.3ms` (cold first request)
- `GET /api/v1/products?limit=24`: `p50=7.6ms`, `p95=27.9ms`
- `GET /api/v1/products/boxy-poplin-overshirt`: `p50=4.2ms`, `p95=7.0ms`
- `GET /api/v1/products/boxy-poplin-overshirt/fit-guide`: `p50=4.6ms`, `p95=13.1ms`
- `GET /api/v1/wishlist`: `p50=1.1ms`, `p95=2.1ms`
- `GET /api/v1/discovery/comparison`: `p50=1.4ms`, `p95=4.3ms`
- All list/detail services use `selectinload(...)` to avoid N+1 query patterns.
