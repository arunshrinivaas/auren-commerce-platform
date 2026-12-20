# AUREN — Storefront Image-Readiness Product Grouping Report

**Status:** `COMPLETED_AND_VERIFIED`  
**Date:** 2026-12-20  
**Machine-Readable Results:** `docs/storefront-image-readiness-grouping-results.json`

---

## 1. Live Database & Classification Summary

Verified directly against `backend/auren_commerce.db` with zero catalogue, variant, stock, pricing, or customer modifications:

- **Products:** `100` (`100` active)
- **Product Variants:** `536`
- **Product Image Records:** `97`
- **Image-Ready (`READY`):** `57` products (every record has `is_primary = 1` and a verified existing file under `frontend/public/`)
- **Awaiting Imagery (`COMING_SOON`):** `43` products
- **Commercially Purchasable (`is_purchasable = true`):** `10` products (unchanged)

### Department Breakdown

| Department | Total | Image-Ready (`READY`) | Coming Soon (`COMING_SOON`) |
|---|---:|---:|---:|
| Clothing | 35 | 35 | 0 |
| Footwear | 10 | 10 | 0 |
| Accessories | 30 | 1 | 29 |
| Form | 5 | 5 | 0 |
| Rituals | 20 | 6 | 14 |
| **Total** | **100** | **57** | **43** |

---

## 2. Classification Methodology & Architecture

1. **Backend Schema & Service:**
   - Added `image_readiness: Literal["READY", "COMING_SOON"]` to `ProductListItemOut` (inherited by `ProductDetailOut`) in `backend/app/commerce/schemas/catalog.py`, kept strictly separate from `availability_state` and `is_purchasable`.
   - In `backend/app/commerce/services/catalog_service.py`:
     - `_is_valid_public_image_path` validates that the primary `ProductImage.image_path` is non-empty, starts with `/`, contains no traversal, and exists on disk under `frontend/public/`.
     - `_image_readiness_rank_expr()` sorts `READY` (`0`) before `COMING_SOON` (`1`) in SQL across `list_products` and `get_collection_by_slug` with deterministic tie-breaking (`Product.id.asc()`), guaranteeing globally consistent two-group ordering across all pages, sort modes (`newest`, `price_asc`, `price_desc`), and filters.
2. **Frontend Storefront Presentation:**
   - Created `frontend/components/product/GroupedProductCatalog.tsx` rendering two consecutive sections:
     - **Section A:** `The Collection` — *"Considered pieces, ready to discover."*
     - **Section B:** `Coming Soon` — *"More from AUREN, arriving in the collection."*
   - Integrated `GroupedProductCatalog` into `/shop`, `/category/[slug]`, `/new-arrivals`, and `/collections/[slug]`.
   - Updated `frontend/components/product/ProductCard.tsx` and `frontend/types/commerce.ts`:
     - `READY` products render their published primary image (`Ready to Ship` if purchasable, `By Enquiry` if commercially unavailable).
     - `COMING_SOON` products render the restrained AUREN `#EAE8E2` architectural `MediaFrame` placeholder (`sublabel="Coming Soon"`) with a `Coming Soon` badge and no product image or purchase action.

---

## 3. Verification Results

- **Backend API Pagination & Ordering (`httpx.AsyncClient`):**
  - Verified all 9 pages (`page_size=12`) across `newest`, `price_asc`, and `price_desc`: `100` unique items, `57` `READY` followed by `43` `COMING_SOON`, `0` intermixing, `10` `is_purchasable`.
- **Backend Pytest Suite:** `.venv/bin/python -m pytest tests/test_catalogue_100.py tests/test_catalogue_60.py tests/test_commerce_api.py tests/test_merchandising_m17_1.py -q` → **13 passed**.
- **Frontend Checks:**
  - `npx tsc --noEmit` → passed.
  - `npm run lint` → passed (`0` errors, `13` pre-existing warnings).
  - `npm run build` → passed.
- **Playwright Storefront Verification (`next start -p 3001 -H 127.0.0.1`):**
  - `PLAYWRIGHT_BASE_URL=http://127.0.0.1:3001 npx playwright test e2e/storefront-visibility-and-layout.spec.ts --reporter=line` → **4 passed**.
  - Desktop (`1440×900`) and mobile (`390×844`) verified across `/shop?page=1..5` (including the page 3 boundary: `9 READY` → `15 COMING_SOON`), `/shop?department=accessories`, `/shop?department=rituals`, and `/shop?department=clothing`: `0` horizontal overflow, `0` intermixing, `0` broken `READY` images, `0` `<img>` tags inside `Coming Soon`.
- **Environment Note:** Port `3000` in the local environment was running an older pre-existing server process; all live browser verifications were executed against a fresh production build on `127.0.0.1:3001`.
