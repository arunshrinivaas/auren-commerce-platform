# AUREN — Registration-to-Login Authentication Defect Report

**Date:** 2026-12-19  
**Machine-Readable Results:** [`docs/customer-registration-login-defect-results.json`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/docs/customer-registration-login-defect-results.json)

---

## 1. Inspected Customer Database Record (Verified Fact)

- **Exists:** Yes (`backend/auren_commerce.db`)
- **Customer ID:** `6bfc88a0-a1ee-4093-b582-eac268abd88a`
- **Account Status:** `is_active = 1`, `role = CUSTOMER`
- **Created At:** `2026-12-19 19:17:41.369857` (UTC)
- **Password Hash:** Valid 97-character `$argon2id$v=19` hash (`valid_argon2id_format = True`).
- **Modifications:** None — the record is completely valid and was preserved untouched.

---

## 2. Root Causes

1. **Why login & session persistence failed on `http://localhost:3000` (prior stale `next start` build):**
   - Before our previous BFF proxy fix (`secure: isHttps`), `frontend/app/api/commerce/[...path]/route.ts` set `secure: process.env.NODE_ENV === "production"` on `auren_token`. When running `next start` over `http://localhost:3000`, browsers rejected the `Secure` cookie over HTTP. Even though `POST /api/commerce/auth/register` (`201`) and `POST /api/commerce/auth/login` (`200`) succeeded on the backend, the browser could not store `auren_token`, so `/api/commerce/account/me` immediately returned `401`.
2. **Why registration showed no loading, confirmation, or error feedback (`frontend/app/account/page.tsx`):**
   - `handleAuthSubmit` had no `submitting` state (no button disable / loading label).
   - `loadAccount()` silently caught errors (`catch { setCustomer(null); }`) after `register()`/`login()` returned, hiding any post-auth `401` or session failure.
   - `statusMsg` was only rendered far below the intelligence panels instead of at the top of the authenticated portal, and `clientFetch` (`frontend/lib/api-client.ts`) did not extract specific `422` validation `errors[0].msg` details.

---

## 3. Fixes Applied

- [`frontend/app/account/page.tsx`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/account/page.tsx):
  - Added `submitting` state (`Signing In…` / `Creating Account…`, disabled button to prevent duplicate submissions).
  - Removed silent error swallowing in `handleAuthSubmit`; if registration succeeds on backend (`201`) but session cookie is unavailable, switches cleanly to `Sign In` while preserving `email` and displaying an explicit notice.
  - Added top-of-portal confirmation banner (`data-testid="account-auth-confirmation"`).
- [`frontend/lib/api-client.ts`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/lib/api-client.ts):
  - Surface FastAPI `errors[0].msg` on `422` alongside `detail` on `400`/`409`/`429`/`500`.

---

## 4. Verification Results (Production `next start` over HTTP)

- **Registration (`POST /api/commerce/auth/register`):** `201 Created` → top confirmation banner `"Your AUREN client account has been created and signed in."` visible ([`auth_register_success.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/auth_register_success.png)).
- **Digital Human / 3D Try-On & Wardrobe:** `/intelligence/tryon` (`GET /api/commerce/intelligence/tryon/body-model` → `200`) and `/intelligence/wardrobe` (`GET /api/commerce/intelligence/wardrobe/items` → `200`).
- **Logout (`POST /api/auth/logout`):** Clears `auren_token`; `/api/commerce/account/me` returns `401`.
- **Duplicate Registration & Wrong Password UI:** Displays `"An account with this email already exists."` (`409`) and `"Invalid email or password."` (`401`).
- **Login (`POST /api/commerce/auth/login`):** `200 OK` → `/api/commerce/account/me` returns `200` ([`auth_login_success.png`](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/auth_login_success.png)).
- **Backend Pytest:** `test_commerce_api.py`, `test_order_privacy_m16_1.py`, `test_tryon_m18_2.py`, `test_digital_wardrobe_m13_1.py` → **16 passed in 7.16s**.
- **Frontend:** `npx tsc --noEmit` (`0` errors), `npm run lint` (`0` errors, `13` warnings), `npm run build` (`22/22` static pages).

---

## 5. Account Usability & Required Action

- **Is your account usable?** **Yes** — customer `6bfc88a0-a1ee-4093-b582-eac268abd88a` is active (`is_active = 1`, `role = CUSTOMER`) with a valid Argon2id hash.
- **Required Action:** Restart the local Next.js server running on port `3000` (if an older process is still serving port `3000`) with the new production build (`cd frontend && npm run build && npm run start`) and hard-refresh `/account`, then sign in with your registered email and password.
