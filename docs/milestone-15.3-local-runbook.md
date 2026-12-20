# AUREN — Milestone 15.3 Free-Stack Local Runbook

## 1. Prerequisites (No Docker Required)

- **Python 3.12+** (`backend/.venv`)
- **Node.js 20+** and `npm` (`frontend/node_modules`)
- **No Docker, PostgreSQL, Redis, MinIO, or external LLM API key is required.**

## 2. Local Startup (Free-Stack Default)

```bash
# 1. Start Backend (SQLite + local uploads + in-memory cache + deterministic AI fallbacks)
cd backend
PYTHONPATH=. .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000

# 2. Start Frontend (in a second terminal)
cd frontend
npm run dev
```

Open `http://127.0.0.1:3000`.

## 3. Health & Readiness Verification

```bash
curl -sf http://127.0.0.1:8000/api/v1/health
# Expected: {"status":"ok","service":"auren-commerce","currency":"INR"}

curl -sf http://127.0.0.1:8000/api/v1/ready
# Expected: {"status":"ready","service":"auren-commerce","environment":"development","database_dialect":"sqlite","schema_version":"022_autonomous_workflows","redis":"in-memory"}
```

## 4. Key Environment Variables

| Variable | Default (Free Local Mode) | Optional External Override |
|---|---|---|
| `COMMERCE_DATABASE_URL` | `sqlite+aiosqlite:///./auren_commerce.db` | `postgresql+asyncpg://...` |
| `REDIS_URL` | `""` (in-memory fallback) | `redis://127.0.0.1:6379/0` |
| `OBJECT_STORAGE_BACKEND` | `local` | `s3` (with `S3_BUCKET_NAME`, `S3_ENDPOINT_URL`) |
| `AUREN_RAG_BACKEND` | `sqlite_hybrid` | — |
| `AUREN_CONCIERGE_PROVIDER` | `deterministic_grounded` | — |
| `GEMINI_API_KEY` | `""` (optional; deterministic fallback active) | User-supplied key (subject to provider quota/pricing) |

## 5. Test Commands

```bash
# Backend free-stack unit & app tests (excludes optional external-infra tests)
cd backend && PYTHONPATH=. .venv/bin/pytest -m "not integration" -q

# Optional external PostgreSQL/Redis integration tests (requires AUREN_PG_TEST_URL & AUREN_REDIS_TEST_URL)
cd backend && PYTHONPATH=. .venv/bin/pytest tests/test_infra_integration_m15_3.py -m integration -v

# Frontend TypeScript, ESLint, production build, and Playwright E2E
cd frontend && npx tsc --noEmit && npm run lint && npm run build
cd frontend && npx playwright test e2e/autonomous-workflows.spec.ts e2e/commerce-intelligence.spec.ts e2e/personalisation-engine.spec.ts e2e/unified-assistant.spec.ts e2e/native-intelligence-integration.spec.ts e2e/post-purchase-care.spec.ts e2e/fit-intelligence.spec.ts e2e/outfit-visualizer.spec.ts e2e/personal-stylist.spec.ts e2e/digital-wardrobe.spec.ts --reporter=list
```
