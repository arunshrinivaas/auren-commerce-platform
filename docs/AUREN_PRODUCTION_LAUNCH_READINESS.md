# AUREN — Production Launch Readiness Checklist

## 1. Platform & Technical Readiness (Verified)

| Domain | Status | Evidence |
|---|---|---|
| 100-Product Catalogue & 5-Department Navigation | **PASS** | `100` products, `536` variants, 2-level `/shop` navigation verified (`21/21` Playwright earlier + `7/7` M11 E2E) |
| Atomic Inventory Reservation & Overselling Protection | **PASS** | Conditional `stock_quantity >= ci.quantity` atomic update in `order_service.py`; `52/52` backend tests passing |
| Synthetic Review Production Isolation | **PASS** | `ENVIRONMENT=production` forces `enable_demo_reviews=False`; RAG & Fit Consensus exclude `SYNTHETIC_DEMO` |
| Security, RBAC, AES-256-GCM Measurements & Recovery Isolation | **PASS** | Recovery Agent & `recovery.db` untouched; `0` TypeScript/ESLint errors; `next build` clean |

## 2. Outstanding Commercial & External Dependencies (Blockers Before Live Launch)

1. **Confirmed Variant-Level Commercial Data (`536` variants)**:
   - Populate `docs/AUREN_MILESTONE_11_COMMERCIAL_READINESS.csv` with confirmed quantities, `OWNED_INVENTORY` vs `SUPPLIER_FULFILMENT`, supplier references, allocations, lead times, weights, dimensions, and return eligibility, then run `import_commercial_activation.py --apply`.
2. **Remaining 67 Primary Product Images (Milestone 9.0)**:
   - Resume `67` outstanding SKUs (`13` Clothing, `30` Accessories, `10` Footwear, `14` Rituals) once the image-generation quota resets (~4h17m11s from `2026-12-17T09:08:56+05:30`).
3. **Live Payment Gateway Integration**:
   - Configure authorised gateway credentials (e.g. Razorpay/Stripe API keys and webhook secret), implement server-side payment intent verification, webhook signature validation, idempotency, and refund/reconciliation handlers.
4. **GST / Tax & Return/Cancellation Policies**:
   - Provide CA-verified HSN/GST rates per department/category to replace `tax_paise = 0` in `order_service.py`, and confirm operational return/cancellation rules and order-cancellation stock release.
5. **Production Environment Secrets & Hosting**:
   - Set `ENVIRONMENT=production`, `JWT_SECRET_KEY`, `AUREN_MEASUREMENT_KEY`, `CORS_ORIGINS`, and database backup/WAL monitoring for deployment.
