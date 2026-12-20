# AUREN — Milestone 5.1 Closure Report

## 1. Resolution of `e2e/product-variant.spec.ts` Failures
- **Fabric & Detail tab locator (`boxy-poplin-overshirt`)**: `ProductGallery.tsx` renders tab 3 with `aria-label="View View 3 of Boxy Poplin Overshirt"` (while its image `alt` is `Fabric & construction detail`). Updated `frontend/e2e/product-variant.spec.ts` to select `gallery.getByRole("tab").nth(2)` and verified it switches the main image to `/images/products/boxy-poplin-overshirt/detail.jpg`.
- **Product gallery visibility across the 10 live products**: `e2e/product-variant.spec.ts` previously fetched `page_size=24` without filtering out `COMING_SOON` concept products from the 100-product catalogue (which intentionally render `Concept Study` placeholders instead of `product-gallery`). Updated the query to `page_size=100` filtered to `!p.is_coming_soon` (the 10 approved RTW products).
- **Result**: `e2e/product-variant.spec.ts` now passes (`2 passed`).

## 2. Isolated Database Restore Verification
- Tested `./scripts/backup_commerce_db.sh` and `./scripts/restore_commerce_db.sh` against an isolated `/tmp/auren_restore_test_*` copy of `backend/auren_commerce.db` without modifying the live database:
  - `PRAGMA integrity_check`: `ok`
  - `PRAGMA foreign_key_check`: 0 errors
  - `schema_migrations`: `11` migrations (`011_recently_viewed_and_comparison` latest)
  - Row counts: `100` products, `536` variants, `7` departments

## 3. `/api/v1/ready` Failure Modes & Production Config
Verified in `backend/tests/test_production_readiness.py`:
- **Healthy DB**: `200 {"status": "ready"}`
- **Database unavailable**: `503 Service Unavailable`
- **Migration mismatch**: `503 Service Unavailable` when `schema_migrations` lacks `011_recently_viewed_and_comparison`
- **Missing critical configuration**: `get_settings()` fails closed (`RuntimeError`) when `ENVIRONMENT=production` lacks `JWT_SECRET_KEY` or `AUREN_MEASUREMENT_KEY`

## 4. Auth Rate Limiting & Spoofed Proxy Headers
Verified in `backend/tests/test_production_readiness.py`:
- `POST /api/v1/auth/login` enforces `429` after 30 requests/60s.
- `POST /api/v1/auth/register` enforces `429` after 20 requests/60s.
- Rate limiting keys on `request.client.host` and ignores untrusted `X-Forwarded-For` headers, so rotating spoofed `X-Forwarded-For` values does not bypass limits.

## 5. SQLite WAL, Busy Timeout, Foreign Keys, Concurrency & Shutdown
Verified in `backend/tests/test_production_readiness.py`:
- `_set_sqlite_pragma` configures `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=5000`, `PRAGMA synchronous=NORMAL`, and `PRAGMA foreign_keys=ON`.
- Executed 15 concurrent async writers and 10 concurrent async readers via `asyncio.gather` on a file-backed SQLite database with zero lock errors, followed by clean `await engine.dispose()`.

## 6. Final Verification Summary
- **Backend Pytest**: `cd backend && PYTHONPATH=. .venv/bin/pytest -q` → `45 passed, 3 warnings in 24.30s`
- **TypeScript & ESLint**: `cd frontend && npx tsc --noEmit && npm run lint` → `0 errors` (4 pre-existing `@next/next/no-img-element` warnings)
- **Production Build**: `cd frontend && npm run build` → Passed
- **Playwright Regression**: `cd frontend && npx playwright test e2e/fit-size-guidance.spec.ts e2e/wishlist.spec.ts e2e/discovery.spec.ts e2e/product-variant.spec.ts e2e/unified-checkout.spec.ts --reporter=list` → `12 passed (44.6s)`

## 7. Remaining Risks / Non-Code Blockers
- Live payment gateway (Razorpay/Stripe) is not yet connected (checkout uses simulated payment).
- In-memory rate-limit buckets are single-process only; migrate to Redis/edge WAF and PostgreSQL before multi-replica scaling.
