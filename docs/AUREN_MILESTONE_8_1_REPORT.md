# AUREN — Milestone 8.1: Full Catalogue Storefront Visibility Report

## 1. Summary
All **100 products** across all five AUREN departments (`clothing: 35`, `form: 5`, `rituals: 20`, `footwear: 10`, `accessories: 30`) are now discoverable on the storefront, search, filters, PDPs, Wishlist, Comparison, and Shopping Concierge with **zero `"Coming Soon"` labels**, while preserving all underlying database `approval_status` (`10 APPROVED`, `90 COMING_SOON`), stock (`89` in-stock variants on the 10 approved products), and prices untouched.

## 2. Availability State Architecture
- **Backend API Contract** (`backend/app/commerce/schemas/catalog.py`, `backend/app/commerce/services/catalog_service.py`):
  - Added `availability_state: "AVAILABLE" | "UNAVAILABLE" | "INACTIVE"` and `is_purchasable: bool` to `ProductListItemOut` / `ProductDetailOut`.
  - `10 APPROVED` in-stock Clothing products → `availability_state = "AVAILABLE"`, `is_purchasable = True`.
  - `90` unfulfilled products (`approval_status = "COMING_SOON"`, `0` stock) → `availability_state = "UNAVAILABLE"`, `is_purchasable = False` (cart/checkout blocked).
- **RAG & Discovery Copy** (`backend/app/commerce/rag/indexer.py`, `concierge.py`, `discovery_service.py`, `review_service.py`):
  - Updated all `"Coming Soon"` / `"Concept"` / `"Est."` strings to `"Currently unavailable"` and re-indexed `100` RAG chunks incrementally.

## 3. Storefront UI Updates
- Updated `ProductCard.tsx`, `ProductPurchasePanel.tsx`, `ProductGallery.tsx`, `ProductDetailView.tsx`, `FindYourFitDrawer.tsx`, `ReviewsAndQuestions.tsx`, `WishlistPageClient.tsx`, `ComparePageClient.tsx`, `RecentlyViewedSection.tsx`, `ConciergeClient.tsx`, and `app/form/page.tsx`:
  - Removed all `"Coming Soon"` badges, `"Concept Study"` claims, and `"Est."` prefixes.
  - Displayed understated `"Currently unavailable"` status and disabled Add to Bag / checkout for the 90 unfulfilled products without fabricating stock or delivery dates.
  - Labelled missing photography as `"Design Preview"` placeholders rather than production photography.

## 4. Verification Results
- **Visibility Audit CSV**: `docs/AUREN_STOREFRONT_VISIBILITY_AUDIT.csv` (`100` rows across all 5 departments).
- **Backend Pytest (`cd backend && PYTHONPATH=. .venv/bin/pytest -q`)**: `49 passed, 3 warnings in 28.57s`
- **TypeScript (`cd frontend && npx tsc --noEmit`) & ESLint (`npm run lint`)**: `0 errors`
- **Production Build (`cd frontend && npm run build`)**: Passed cleanly
- **Playwright E2E (`cd frontend && npx playwright test e2e/full-catalogue-visibility.spec.ts e2e/concierge.spec.ts e2e/fit-size-guidance.spec.ts e2e/wishlist.spec.ts e2e/discovery.spec.ts e2e/product-variant.spec.ts e2e/unified-checkout.spec.ts --reporter=list`)**: `14 passed (46.8s)`
