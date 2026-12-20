# AUREN — Milestone 12: Closure Report

## 1. Summary

Milestone 12 removed customer-facing prototype, demo, and placeholder terminology across the AUREN storefront and enforced server-side exclusion of all `1,000` `SYNTHETIC_DEMO` reviews from public APIs and UI. Unfulfilled (`By Enquiry`) products now offer a discreet **"Enquire about this piece"** workflow while remaining strictly blocked from cart and checkout.

## 2. Deliverables & Changes

- **Audits & Reports**:
  - `docs/AUREN_MILESTONE_12_AUTHENTICITY_AUDIT.md`
  - `docs/AUREN_CUSTOMER_FACING_COPY_AUDIT.csv`
  - `docs/AUREN_REVIEW_PRODUCTION_ISOLATION_REPORT.md`
  - `docs/AUREN_MILESTONE_12_CLOSURE_REPORT.md`
- **Backend**:
  - `backend/app/core/config.py` — `AUREN_ENABLE_DEMO_REVIEWS` defaults to `"false"`.
  - `backend/app/commerce/migrations/runner.py` — Migration `015_product_enquiries`.
  - `backend/app/commerce/models/inquiry.py`, `schemas/inquiry.py`, `services/inquiry_service.py`, `routers/contact.py` — `ProductEnquiry` model, `POST /api/v1/products/{slug}/enquire` (requires explicit consent; creates zero orders), and `GET /api/v1/admin/enquiries` (`ADMIN`/`CURATOR`).
  - `backend/app/commerce/services/catalog_service.py` — Changed unfulfilled `provenance_label` from `"Currently unavailable"` to `"By Enquiry"`.
- **Frontend**:
  - `frontend/components/reviews/ReviewsAndQuestions.tsx` — Removed all Demo Reviews UI; displays `"Be the first to share your experience."` when no genuine reviews exist.
  - `frontend/components/product/ProductPurchasePanel.tsx` & `frontend/lib/api-client.ts` — Replaced `"Currently Unavailable"` with `"By Enquiry"` and interactive `"Enquire about this piece"` form.
  - `frontend/components/product/ProductCard.tsx`, `ProductGallery.tsx`, `ProductDetailView.tsx`, `WishlistPageClient.tsx`, `ComparePageClient.tsx`, `RecentlyViewedSection.tsx`, `ConciergeClient.tsx`, `Footer.tsx`, `checkout/page.tsx`, `orders/[orderNumber]/page.tsx` — Replaced prototype copy (`Design Preview`, `Currently unavailable`, `Simulated Development Checkout`, `Total Paid (Simulated)`).

## 3. Verification Results

- **Backend Pytest** (`cd backend && PYTHONPATH=. .venv/bin/pytest -q`): **54 passed**, `3` pre-existing FastAPI deprecation warnings (`26.02s`).
- **TypeScript (`cd frontend && npx tsc --noEmit`) & ESLint (`npm run lint`)**: `0` errors (`4` pre-existing `no-img-element` warnings).
- **Production Build (`cd frontend && npm run build`)**: Passed cleanly.
- **Playwright E2E** (10 specs: `synthetic-reviews`, `full-catalogue-visibility`, `shop-navigation`, `shop-visual`, `unified-checkout`, `concierge`, `fit-size-guidance`, `wishlist`, `discovery`, `product-variant`): **23 passed (56.7s)**, `0` failed, `0` skipped.

## 4. Remaining Exceptions (Not Fabricated)

1. **67 Product Images (Milestone 9.0)**: `67 / 100` products still show archival studio reference plates (`Studio photography is being prepared for this piece`) until image-generation quota resets.
2. **Product Subtitle Metadata**: Existing DB `subtitle` values on unfulfilled products still contain `"Proposed Concept · ..."` in `products.subtitle` (preserved to avoid unrequested DB catalog mutations).
3. **Live Payment Gateway & Commercial Onboarding (Milestone 11)**: Checkout displays an honest `"Payment Preview Notice"` until real gateway credentials, CA-verified GST/HSN rates, and confirmed variant-level commercial data are onboarded.
