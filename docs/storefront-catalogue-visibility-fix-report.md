# AUREN — Storefront Catalogue Visibility & Layout Fix Report

**Date:** 2026-12-19  
**Audit Report:** [`docs/storefront-catalogue-visibility-audit.md`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/storefront-catalogue-visibility-audit.md)  
**Test Results JSON:** [`docs/storefront-catalogue-visibility-test-results.json`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/storefront-catalogue-visibility-test-results.json)

---

## 1. Root Causes Identified

1. **`/category/[slug]` failed or undercounted for department slugs:**
   - `/category/footwear`, `/category/rituals`, `/category/clothing`, and `/category/form` returned **HTTP 404** because `CategoryPage` only checked `categories` (subcategories), not department slugs.
   - `/category/accessories` matched a legacy subcategory (`5` items) instead of the `AUREN Accessories` department (`30` items).
2. **Silent `0`-product fallback on `/shop` Level 1 when backend was unreachable:**
   - `frontend/app/shop/page.tsx` Level 1 used `fetchCategories().catch(() => [])`, rendering `0 items` across department cards instead of surfacing a backend connectivity error (reproduced on the stale server on port `3000`).
3. **Fallback `MediaFrame` corner label collision:**
   - On missing-image `Editorial Plate` cards, top-right `EDITORIAL PLATE` and bottom `FORM. FUNCTION.` / `3:4` labels collided with `ProductCard` `By Enquiry` badges and `Compare` / `Wishlist` buttons.
4. **Layout centering & `main` full-width guarantee:**
   - Verified `.auren-container` is centered at `1440px`, `1536px`, and `1920px` with zero horizontal overflow, and added explicit `w-full` on `<main>` in `frontend/app/layout.tsx`.

---

## 2. Files Changed

- [`frontend/app/category/[slug]/page.tsx`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/category/%5Bslug%5D/page.tsx) — Redirect department slugs (`clothing`, `footwear`, `accessories`, `form`, `rituals`) to `/shop?department=<slug>` while preserving query filters.
- [`frontend/app/shop/page.tsx`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/shop/page.tsx) — Surface backend errors in Level 1 department directory instead of silently rendering `0 items`.
- [`frontend/app/layout.tsx`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/layout.tsx) — Add explicit `w-full` to `<main className="flex-1 w-full">`.
- [`frontend/components/shared/MediaFrame.tsx`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/components/shared/MediaFrame.tsx) — Remove corner-colliding fallback labels so `ProductCard` badges and action buttons render cleanly without overlap.
- [`frontend/e2e/storefront-visibility-and-layout.spec.ts`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/e2e/storefront-visibility-and-layout.spec.ts) — Added Playwright coverage for all 5 departments, `/category/<dept>` redirects, `Ready to Ship` vs `View All`, PDP navigation, and horizontal centering across desktop/tablet/mobile viewports.

---

## 3. Department Counts (Verified API & UI)

| Department | Total Active | Ready to Ship | By Enquiry |
|---|---:|---:|---:|
| Clothing | 35 | 10 | 25 |
| Accessories | 30 | 0 | 30 |
| Rituals | 20 | 0 | 20 |
| Footwear | 10 | 0 | 10 |
| Form | 5 | 0 | 5 |
| **Total** | **100** | **10** | **90** |

---

## 4. Verification Results

- **Backend Pytest:** `cd backend && .venv/bin/python -m pytest tests/test_catalogue_100.py tests/test_catalogue_60.py tests/test_commerce_api.py tests/test_merchandising_m17_1.py -q` → **13 passed in 7.12s**.
- **Frontend Typecheck & Lint:** `npx tsc --noEmit && npm run lint` → **0 errors** (13 pre-existing warnings).
- **Frontend Production Build:** `npm run build` → **succeeded** (`22/22` static pages generated).
- **Playwright E2E (`e2e/storefront-visibility-and-layout.spec.ts`):** **4 passed (48.5s)**.
- **Screenshots:**
  - Before (port `3000` stale SSR): [`repro_port3000_footwear_1536.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/repro_port3000_footwear_1536.png)
  - After (verified `1536×900`): [`fixed_footwear_1536.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/fixed_footwear_1536.png)
