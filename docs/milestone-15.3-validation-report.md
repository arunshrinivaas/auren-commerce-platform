# AUREN — Milestone 15.3 Lightweight Free-Stack Validation Report

## 1. Acceptance Criteria Summary

| Acceptance Criterion | Status | Evidence |
|---|---|---|
| 1. AUREN starts locally without Docker | **VERIFIED** | `uvicorn app.main:app` started on `127.0.0.1:8015` with `GEMINI_API_KEY=""`, `REDIS_URL=""`, `OBJECT_STORAGE_BACKEND="local"`; `/api/v1/health` (`200`), `/api/v1/ready` (`200`), `/api/v1/products?page_size=5` (`200`) |
| 2. SQLite works as default database | **VERIFIED** | `COMMERCE_DATABASE_URL` defaults to `sqlite+aiosqlite:///./auren_commerce.db`; `/api/v1/ready` reported `database_dialect: "sqlite"`, `schema_version: "022_autonomous_workflows"` |
| 3. Local file storage works securely | **VERIFIED** | `ObjectStorageService` defaults to `local` (`backend/uploads/private/customers/{id}/...`), enforces MIME/size limits, customer ownership, and HMAC signed URLs (`test_object_storage_validation_and_ownership` PASSED) |
| 4. Redis, PostgreSQL & S3 are optional | **VERIFIED** | App runs with in-memory Redis fallback (`redis: "in-memory"`), SQLite default, and local disk storage; optional PostgreSQL/Redis/S3 adapters remain preserved |
| 5. No mandatory paid service or subscription | **VERIFIED** | No paid cloud, email, SMS, storage, or LLM subscription required for startup or core shopping |
| 6. Existing shopping & intelligence preserved | **VERIFIED** | **88 passed** backend tests + **10 passed** Playwright E2E specs covering Wardrobe, Stylist, Visualizer, Fit, Care, Unified Assistant, Personalisation, Commerce Intelligence, and Autonomous Workflows |
| 7. Core shopping works when AI provider unavailable | **VERIFIED** | Startup & API checks ran with `GEMINI_API_KEY=""` and `AUREN_CONCIERGE_PROVIDER="deterministic_grounded"`; deterministic fallbacks active |
| 8. Tests & production build pass | **VERIFIED** | Backend `88 passed`, `tsc --noEmit` (0 errors), `eslint` (0 errors, 11 warnings), `next build` (20/20 static pages), Playwright `10 passed (37.1s)` |

## 2. Test Results Breakdown

### Free-Stack Automated Verification (`VERIFIED`)
- **Backend Unit & App Suite** (`cd backend && PYTHONPATH=. .venv/bin/pytest -m "not integration" -q`): **88 passed, 5 deselected, 3 warnings in 17.38s**
- **Frontend TypeScript & ESLint**: `npx tsc --noEmit` (0 errors), `npm run lint` (0 errors, 11 warnings)
- **Frontend Production Build**: `npm run build` (`Next.js 16.5.2 (Turbopack)`, 20/20 static pages generated)
- **Playwright E2E Suite** (10 specs: `autonomous-workflows`, `commerce-intelligence`, `personalisation-engine`, `unified-assistant`, `native-intelligence-integration`, `post-purchase-care`, `fit-intelligence`, `outfit-visualizer`, `personal-stylist`, `digital-wardrobe`): **10 passed (37.1s)**

### Optional External-Infrastructure Tests (Reported Separately)
- **PostgreSQL 16 + Redis 8 Integration Suite** (`backend/tests/test_infra_integration_m15_3.py`, `-m integration`): Deselected from the default free-stack run (`5 deselected`). Previously **VERIFIED** (`5 passed in 2.77s`) against isolated local PostgreSQL 16.15 and Redis 8.12.0; optional for free-stack local development.
- **Docker Compose / MinIO Container Tests**: **BLOCKED** locally (`docker` and `minio` not installed); optional and not required for the free-stack local workflow.
