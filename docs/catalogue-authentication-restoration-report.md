# AUREN — Storefront & Customer Authentication Restoration Report

**Date:** 2026-12-19  
**Machine-Readable Results:** [`docs/catalogue-authentication-restoration-results.json`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/catalogue-authentication-restoration-results.json)

---

## 1. Root-Cause Analysis

### Task 1 — 100-Product Catalogue Visibility
- **Database & Backend:** All `100` active products (`Clothing: 35`, `Accessories: 30`, `Rituals: 20`, `Footwear: 10`, `Form: 5`) are present in `backend/auren_commerce.db` and returned across 5 pages (`24 + 24 + 24 + 24 + 4 = 100` unique slugs) by `GET /api/v1/products?sort=newest&page_size=24`.
- **Frontend Pagination Gap Fixed:** `pageHref(targetPage)` in [`frontend/app/shop/page.tsx`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/shop/page.tsx) omitted `ready_to_ship` when navigating between pages, and `/shop` previously relied on a running backend (returning empty if Next.js ran against a stopped backend).

### Task 2 — Customer Login Failure
- **Disabled Demo Account:** The legacy demo customer record (`00000000-0000-4000-8000-00000000de30`, `is_active = 0`, `password_hash = "!disabled-demo-a..."`) was intentionally disabled during Milestone 12 and cannot be recovered without violating authenticity rules. Existing genuine Argon2id customer rows (`375`) remain intact.
- **Production HTTP Cookie Bug Fixed:** [`frontend/app/api/commerce/[...path]/route.ts`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/api/commerce/%5B...path%5D/route.ts) set `secure: process.env.NODE_ENV === "production"` on `auren_token` and session cookies, which causes browsers (notably Safari) to reject cookies when running `next start` locally over `http://`. Updated to `secure: isHttps` (checking `request.nextUrl.protocol === "https:"` or `x-forwarded-proto === "https"`).
- **Non-Argon2 Hash Crash Fixed:** [`backend/app/core/security.py`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/core/security.py) `verify_password()` now safely returns `False` instead of raising `UnknownHashError` (`500`) if called against non-Argon2 hashes (e.g. `not-for-login`).

---

## 2. Files Changed & Database State

- [`backend/app/core/security.py`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/core/security.py) — Safe `verify_password` guard for non-Argon2 hashes.
- [`frontend/app/api/commerce/[...path]/route.ts`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/api/commerce/%5B...path%5D/route.ts) — `isHttps`-derived `secure` cookie flag for `auren_token` and session cookies.
- [`frontend/app/shop/page.tsx`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/shop/page.tsx) — Preserve `ready_to_ship` in `pageHref`.
- **Database Changes:** `0` migrations, `0` schema changes, `0` demo accounts created or re-enabled.

---

## 3. Acceptance Status

### Implemented
- Safe `verify_password` non-Argon2 guard (`401` instead of `500`).
- HTTP-compatible `secure: isHttps` cookie persistence in `next start` production mode.
- `ready_to_ship` preservation in `/shop` pagination.

### Verified
- **100-Product Catalogue:** `UI_100_PAGINATION` verified `100` unique products across 5 pages of `/shop?sort=newest`, plus department totals (`35 / 30 / 20 / 10 / 5`).
- **Authentication & Authorization (Production `next start` over HTTP):**
  - Real registration (`201 Created`) + HttpOnly `auren_token` cookie persistence.
  - Duplicate registration rejected (`409`).
  - Wrong password & unknown email rejected (`401 Invalid email or password.`).
  - Invalid JWT & unauthenticated requests rejected (`401`).
  - Logout clears `auren_token` (`401` on `/account/me` afterward); subsequent login succeeds (`200`).
- **Digital Human, 3D Try-On & Wardrobe:** Authenticated browser session accessed `/intelligence/tryon` (`GET /api/commerce/intelligence/tryon/body-model` → `200`) and `/intelligence/wardrobe` (`GET /api/commerce/intelligence/wardrobe/items` → `200`).
- **Backend Pytest:** `19 passed` across `test_catalogue_100.py`, `test_catalogue_60.py`, `test_commerce_api.py`, `test_merchandising_m17_1.py`, `test_tryon_m18_2.py`, `test_digital_wardrobe_m13_1.py`, `test_mhr_live_pipeline_m18_5_2.py`.
- **Frontend:** `npx tsc --noEmit` (`0` errors), `npm run lint` (`0` errors, `13` warnings), `npm run build` (`22/22` static pages).

### Not Verified
- Live physical webcam hardware capture in headless Chromium (covered in backend MHR pipeline tests; live browser camera permission requires an interactive user session).
- Garment-aware cloth draping/collision physics (Digital Human body reconstruction and procedural/MHR GLB preview are verified; full garment cloth simulation is outside current scope).

### Blocked
- None.

### Requires Your Action
- Register your own customer account at `/account` (`Create Account`) with your preferred email and password, since the legacy demo account remains intentionally disabled and no test credentials were left in the database.
