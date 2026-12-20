# AUREN — Milestone 17.1A Merchandising Report

## 1. Implementation

- **Backend (`backend/app/commerce/routers/catalog.py`, `backend/app/commerce/services/catalog_service.py`)**:
  - Added `ready_to_ship: bool | None = Query(default=None)` to `GET /api/v1/products` and `list_products`.
  - When `ready_to_ship=True`, filters to `Product.approval_status == "APPROVED"` and an active variant with `ProductVariant.stock_quantity > 0` (preserving `size`, `color`, `department`, `category`, `q`, `sort`, and pagination).
- **Frontend (`frontend/lib/server-api.ts`, `frontend/components/product/ProductFilters.tsx`, `frontend/app/shop/page.tsx`, `frontend/app/category/[slug]/page.tsx`)**:
  - Added prominent one-click `Ready to Ship` toggle (`data-testid="ready-to-ship-filter"`) in `ProductFilters.tsx` and `Ready to Ship` quick link (`data-testid="shop-ready-to-ship-link"`) on `/shop`.

## 2. Verification

- `cd backend && PYTHONPATH=. .venv/bin/pytest tests/test_merchandising_m17_1.py -q`: **1 passed in 0.29s** (verifying `COMING_SOON` / `0`-stock exclusion and `APPROVED` in-stock filtering).
- Playwright `e2e/milestone-17.1-loop.spec.ts`: Verified `/shop?ready_to_ship=true` (`10 products`) and `/category/shirts?ready_to_ship=true` (`2 products`) at `1440×900` and `390×844` with `0` overflow.
