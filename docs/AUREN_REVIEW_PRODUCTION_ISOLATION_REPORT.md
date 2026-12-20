# AUREN — Milestone 12: Review Production Isolation Report

## 1. Server-Side Exclusion by Default

- `Settings.enable_demo_reviews` in `backend/app/core/config.py` now defaults to `False` (`AUREN_ENABLE_DEMO_REVIEWS` defaults to `"false"`, and is unconditionally forced to `False` when `ENVIRONMENT=production`).
- Public `GET /api/v1/products/{slug}/reviews` (`list_product_reviews`) returns:
  - `reviews: []`
  - `total_reviews: 0`
  - `average_rating: null`
  - `genuine_review_count: 0`, `genuine_review_average: null`
  - `demo_review_count: 0`, `demo_review_average: null`
  - `demo_reviews_enabled: false`
- All `1,000` `SYNTHETIC_DEMO` rows remain in `product_reviews` strictly isolated by `review_origin = 'SYNTHETIC_DEMO'` and `is_demo = 1` for isolated development testing, with `0` `verified_purchase = 1` flags and `0` `review_eligibility` records.

## 2. Intelligence, Fit & Operational Isolation

- **Shopping Concierge / RAG**: `rag/indexer.py` and `rag/tools.py` (`tool_get_published_review_insights`) filter `ProductReview.review_origin == "CUSTOMER"` and `ProductReview.is_demo.is_(False)` unconditionally.
- **Fit Consensus**: `fit_service.py` (`_get_review_fit_consensus`) filters `ProductReview.review_origin == "CUSTOMER"` and `ProductReview.is_demo.is_(False)` unconditionally.
- **Operational Guard**: `toggle_helpful_vote`, `report_review`, and `upsert_review_response` reject `SYNTHETIC_DEMO` reviews with `ReviewForbiddenError`.

## 3. Frontend Empty State & UI Removal

- Removed `Demo Reviews` tab, `Demo Reviews` badge, synthetic disclosure banner, `Demo` card tag, and synthetic averages from `frontend/components/reviews/ReviewsAndQuestions.tsx`.
- When no genuine customer reviews exist, `ReviewsAndQuestions.tsx` displays `"Be the first to share your experience."` without any artificial rating or zero-star placeholder, while keeping verified review submission available to eligible customers.
