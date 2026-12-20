# AUREN — Milestone 10: Synthetic Customer Reviews & Ratings Report

## 1. Summary

Generated and integrated **1,000 deterministic synthetic demonstration reviews** (`10` reviews per product across all `100` active products and all `5` departments) with strict provenance isolation (`review_origin = 'SYNTHETIC_DEMO'`), separate genuine vs. demo aggregates, explicit demo UI labelling, and production fail-closed exclusion.

## 2. Dataset & Distribution Verification

- **Seeder Script**: `backend/app/commerce/seed_synthetic_reviews.py` (deterministic UUIDv5 IDs, `--dry-run`, `--rollback`, production guard, single-transaction insertion).
- **Idempotency**: First run inserted `1,000` (`skipped: 0`); second run inserted `0` (`skipped: 1,000`).
- **Department Counts**:
  - AUREN Clothing: `350` reviews (`35` products)
  - AUREN Accessories: `300` reviews (`30` products)
  - AUREN Rituals: `200` reviews (`20` products)
  - AUREN Footwear: `100` reviews (`10` products)
  - AUREN Form: `50` reviews (`5` products)
- **Rating Distribution**: `5★: 350`, `4★: 300`, `3★: 200`, `2★: 100`, `1★: 50` (exact match).
- **Audit CSV**: `docs/AUREN_SYNTHETIC_REVIEWS_AUDIT.csv` (`100` rows, `0` synthetic `verified_purchase = 1` flags).

## 3. Schema, Backend & Frontend Changes

- `backend/app/commerce/migrations/runner.py` — Added `014_review_provenance_and_category_attrs` (`review_origin`, `reviewer_display_name`, `category_ratings_json`, `ix_product_reviews_origin`).
- `backend/app/commerce/models/reviews.py` & `backend/app/commerce/schemas/reviews.py` — Added provenance fields, `category_ratings`, and separated `genuine_review_*` vs `demo_review_*` aggregate fields.
- `backend/app/core/config.py` — Added `enable_demo_reviews` (`AUREN_ENABLE_DEMO_REVIEWS`, forced `False` in `production`).
- `backend/app/commerce/services/review_service.py` — Separated genuine vs demo aggregates, blocked votes/reports/staff-responses on `SYNTHETIC_DEMO` reviews, and enabled demo review display on `COMING_SOON` products only when `demo_reviews_enabled=True`.
- `backend/app/commerce/services/fit_service.py`, `backend/app/commerce/rag/indexer.py`, `backend/app/commerce/rag/tools.py` — Enforced unconditional `review_origin == 'CUSTOMER'` and `is_demo == False` filtering.
- `frontend/types/commerce.ts` & `frontend/components/reviews/ReviewsAndQuestions.tsx` — Added `Demo Reviews` badge, synthetic disclosure banner, category-specific attribute averages, and `"Demo"` card tag (omitting `"Verified Purchase"`, Helpful, and Report controls on synthetic reviews).

## 4. Verification Results

- **Backend Pytest (`cd backend && PYTHONPATH=. .venv/bin/pytest -q`)**: **52 passed**, `3` pre-existing FastAPI `HTTP_422_UNPROCESSABLE_ENTITY` deprecation warnings (`32.37s`), including `backend/tests/test_synthetic_reviews_m10.py` (idempotency, rollback preserving genuine reviews, production exclusion, RAG/fit exclusion, and separate aggregates).
- **TypeScript (`cd frontend && npx tsc --noEmit`)**: `0` errors.
- **ESLint (`cd frontend && npm run lint`)**: `0` errors (`4` pre-existing `@next/next/no-img-element` warnings).
- **Production Build (`cd frontend && npm run build`)**: Passed cleanly.
- **Playwright E2E (`cd frontend && npx playwright test e2e/synthetic-reviews.spec.ts --reporter=list`)**: **2 passed (5.2s)**, plus **10 passed** across `concierge.spec.ts`, `fit-size-guidance.spec.ts`, `product-variant.spec.ts`, and `shop-navigation.spec.ts`.
