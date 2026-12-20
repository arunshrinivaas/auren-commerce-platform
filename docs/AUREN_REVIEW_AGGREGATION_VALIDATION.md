# AUREN — Milestone 10: Review Aggregation & Isolation Validation

## 1. Provenance Separation

- Added `review_origin` (`'CUSTOMER'` | `'SYNTHETIC_DEMO'`) with `CHECK (review_origin IN ('CUSTOMER', 'SYNTHETIC_DEMO'))` and index `ix_product_reviews_origin` in migration `014_review_provenance_and_category_attrs`.
- Added `reviewer_display_name` on `product_reviews` and `category_ratings_json` on `review_attributes`.
- All 1,000 synthetic rows are stored with `review_origin = 'SYNTHETIC_DEMO'`, `is_demo = 1`, `verified_purchase = 0`, `order_item_id = NULL`, and linked to the disabled non-login system account `00000000-0000-4000-8000-00000000de30` (`demo-reviewer@auren.invalid`).

## 2. Separate Aggregates (Never Mixed)

`ProductReviewSummaryOut` exposes strictly separated aggregate fields:

| Field | Source | Behaviour when only synthetic reviews exist |
|---|---|---|
| `genuine_review_average` | `CUSTOMER` only | `null` |
| `genuine_review_count` | `CUSTOMER` only | `0` |
| `average_rating` | `CUSTOMER` only | `null` |
| `total_reviews` | `CUSTOMER` only | `0` |
| `demo_review_average` | `SYNTHETIC_DEMO` only (when `enable_demo_reviews=True`) | `3.80` – `4.00` (varies per product) |
| `demo_review_count` | `SYNTHETIC_DEMO` only (when `enable_demo_reviews=True`) | `10` |
| `demo_reviews_enabled` | `ENVIRONMENT != 'production' and AUREN_ENABLE_DEMO_REVIEWS == 'true'` | `true` in dev/demo, `false` in production |

## 3. Production, RAG, Fit & Operational Isolation

- **Production mode (`ENVIRONMENT=production`)**: `Settings.enable_demo_reviews` is unconditionally forced to `False`. `list_product_reviews` returns `demo_review_count = 0`, `demo_review_average = None`, and `reviews = []` for both `APPROVED` and `COMING_SOON` products. `seed_synthetic_reviews.py` raises `RuntimeError` in production.
- **Shopping Concierge / RAG**: Both `backend/app/commerce/rag/indexer.py` and `backend/app/commerce/rag/tools.py` (`tool_get_published_review_insights`) filter `ProductReview.review_origin == "CUSTOMER"` and `ProductReview.is_demo.is_(False)` unconditionally.
- **Fit Consensus**: `backend/app/commerce/services/fit_service.py` (`_get_review_fit_consensus`) filters `ProductReview.review_origin == "CUSTOMER"` and `ProductReview.is_demo.is_(False)` unconditionally.
- **Operational Tables**: `toggle_helpful_vote`, `report_review`, and `upsert_review_response` reject `SYNTHETIC_DEMO` reviews with `ReviewForbiddenError`, preventing contamination of `review_votes`, `review_reports`, `review_responses`, and `review_audit_logs`.
- **Verified Purchase & Eligibility**: `0` synthetic reviews have `verified_purchase = 1`, and `0` `review_eligibility` records were created.

## 4. Verified Dataset Totals (from `backend/auren_commerce.db`)

- **Total Synthetic Reviews**: `1,000` (`100` active products × `10` reviews each)
- **Department Breakdown**: Clothing `350`, Accessories `300`, Rituals `200`, Footwear `100`, Form `50`
- **Rating Distribution**: `5★: 350`, `4★: 300`, `3★: 200`, `2★: 100`, `1★: 50`
- **Foreign Key Integrity**: `PRAGMA foreign_key_check` returned `[]` (0 errors)
