# AUREN — Backend Route & Next.js Proxy Alignment Report

**Date:** 2026-12-19

---

## 1. Registered FastAPI Routes vs. Mismatched Paths

Inspected from `app.openapi()` (`161` registered paths):

| Capability | Mismatched Path (`404`) | Actual Registered FastAPI / BFF Route | Proxied Frontend Path |
|---|---|---|---|
| Health | `/api/system/health` | `GET /api/v1/health` (and `GET /api/v1/ready`) | `/api/commerce/health` (and `/api/commerce/ready`) |
| Current Customer | `/api/commerce/auth/me` (`→ /api/v1/auth/me`) | `GET /api/v1/account/me`, `PUT /api/v1/account/me` | `/api/commerce/account/me` |
| Registration | — | `POST /api/v1/auth/register` | `/api/commerce/auth/register` |
| Login | — | `POST /api/v1/auth/login` | `/api/commerce/auth/login` |
| Logout | — | Next.js BFF `POST /api/auth/logout` (clears `auren_token` cookie; FastAPI uses stateless Bearer JWTs) | `/api/auth/logout` |
| Catalogue | — | `GET /api/v1/products` | `/api/commerce/products` |

- **Codebase Search:** Confirmed `0` occurrences of `/api/system/health` or `auth/me` in `frontend/` or `backend/` source code (`frontend/lib/api-client.ts` already calls `/account/me`, `/auth/register`, `/auth/login`, and `/api/auth/logout`).

---

## 2. Proxy Prefix & Source-Level Fix

- **Proxy Transformation (`frontend/app/api/commerce/[...path]/route.ts`):**
  - `targetUrl = ${backendBase}/api/v1/${joinedPath}${request.nextUrl.search}`
  - `/api/v1` is already appended by the Next.js proxy.
- **Source Fix ([`frontend/lib/config.ts`](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/lib/config.ts)):**
  - `getServerBackendUrl()` now also honours `AUREN_API_URL` (documented in `frontend/.env.example`) and strips any trailing `/api/v1` (`replace(/\/+$/, "").replace(/\/api\/v1$/, "")`) so `/api/v1` is never duplicated when an environment variable includes the prefix.

---

## 3. Verification Results (Production `next start` Proxy → Live FastAPI `:8000`)

- `GET /api/commerce/health` → `200` (`{"status":"ok","service":"auren-commerce","currency":"INR"}`)
- `GET /api/commerce/ready` → `200` (`{"status":"ready","service":"auren-commerce","database_dialect":"sqlite",...}`)
- `GET /api/commerce/products?page_size=24` → `200` (`total: 100`)
- `POST /api/commerce/auth/register` → `201` → `GET /api/commerce/account/me` → `200`
- `POST /api/auth/logout` → `200` → `GET /api/commerce/account/me` → `401`
- `POST /api/commerce/auth/login` → `200` → `GET /api/commerce/account/me` → `200`
- **Backend Pytest:** `test_commerce_api.py`, `test_catalogue_100.py`, `test_production_readiness.py` → **16 passed in 7.01s**.
- **Frontend:** `npx tsc --noEmit` (`0` errors), `npm run lint` (`0` errors, `13` warnings), `npm run build` (`22/22` static pages).
- **Database Integrity:** Existing SQLite database, customer account (`6bfc88a0-a1ee-4093-b582-eac268abd88a`), password hashes, and 100-product catalogue preserved untouched; ephemeral test customer cleaned up.
