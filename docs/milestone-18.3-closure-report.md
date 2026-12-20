# AUREN — Milestone 18.3 Closure Report
## Unified Customer Intelligence & Specialist Agent Integration

**Status**: Complete  
**Date**: 2026-12-17  

---

## 1. Architecture & Capability Ownership

Milestone 18.3 unifies AUREN's intelligence stack around a central, permission-scoped **Unified Customer Intelligence Engine** while keeping deterministic engines strictly separate from Google ADK agents.

### True ADK Agents vs. Deterministic Engines
| Capability | Execution Model | Ownership / File |
|---|---|---|
| `auren_intelligence_orchestrator` | Google ADK Root Orchestrator | [orchestrator.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/intelligence/orchestrator.py) |
| `personal_stylist` | Google ADK Agent + deterministic wardrobe/gap matching | [stylist.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/intelligence/stylist.py) |
| `post_purchase_care` | Google ADK Agent + verified care DB + consented reminders | [care.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/intelligence/care.py) |
| `unified_customer_intelligence` | Deterministic Engine (permission-scoped context + cache + feedback) | [customer_intelligence.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/intelligence/customer_intelligence.py) |
| `occasion_intelligence` | Deterministic Engine with optional ADK explanation (`DETERMINISTIC_FALLBACK` when LLM disabled/unavailable) | [customer_intelligence.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/intelligence/customer_intelligence.py) |
| `fit_intelligence` / `3D Try-On` | Deterministic Fit Engine + local AES-256-GCM decryption | [fit_intel.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/intelligence/fit_intel.py), [tryon_service.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/services/tryon_service.py) |
| `commerce_intelligence` | Deterministic Commerce Engine (authoritative stock/price) | [commerce_intelligence_service.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/services/commerce_intelligence_service.py) |

All capabilities are registered in [registry.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/intelligence/registry.py) and exposed via `/api/v1/intelligence/capabilities`.

---

## 2. Context Data Sources, Consent Boundaries & Cache Invalidation

Implemented in [customer_intelligence.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/intelligence/customer_intelligence.py), [customer_intelligence.py (schemas)](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/schemas/customer_intelligence.py), and [customer_intelligence.py (router)](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/routers/customer_intelligence.py):

- **Explicit Confirmed Profile**: Read from `customer_personalisation_profiles` (`preferred_styles`, `excluded_colors`, `preferred_materials`, `preferred_fits`, `budget_min_paise`, `budget_max_paise`, `preferred_sizes`, `preferred_units`).
- **Non-PII Measurement Posture**: Read from `customer_measurement_profiles` **only** when `MEASUREMENT_STORAGE` consent is active; raw cm/in values are never exposed in the shared context.
- **Owned Wardrobe & Purchases**: Read from `wardrobe_items` (including foundational wardrobe gap detection) and `orders`/`order_items`.
- **Consented Discovery & Derived Signals**: `SavedCollectionItem` (wishlist), `ComparisonItem`, `RecentlyViewedItem`, and `BehaviouralEventModel` feedback signals are assembled **only** when `PERSONALISATION` consent is granted. Revoking `PERSONALISATION` immediately clears derived signals and discovery IDs.
- **Cache & Automatic Invalidation**: Per-customer TTL cache (`120s`, `cache_hit` flag) automatically evicted via `invalidate_customer_context(customer_id)` in [personalisation_service.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/services/personalisation_service.py) and [privacy_service.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/services/privacy_service.py), and on feedback submission.

---

## 3. Feedback Loop & Contextual Integration

- **Feedback Loop (`POST /api/v1/intelligence/unified/feedback`)**: Records `USEFUL`, `NOT_USEFUL`, `FIT_CORRECT`, `FIT_INCORRECT`, `STYLE_MATCH`, `STYLE_MISMATCH`, `SAVED_OUTFIT`, `PURCHASED`, and `REJECTED` signals in `behavioural_events` (when `PERSONALISATION` consent is granted), updating `derived_signals` (`confirmed=False`) without ever overwriting `confirmed_profile` explicit attributes.
- **Frontend Contextual UI**:
  - [UnifiedCustomerIntelligencePanel.tsx](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/components/intelligence/UnifiedCustomerIntelligencePanel.tsx) mounted on [account/page.tsx](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/account/page.tsx) (no global floating chatbot added).
  - API client & TypeScript contracts updated in [commerce.ts](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/types/commerce.ts) and [api-client.ts](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/lib/api-client.ts).

---

## 4. Verification Results

| Check | Scope / Command | Result |
|---|---|---|
| Backend pytest suite | `cd backend && PYTHONPATH=. .venv/bin/pytest -m "not integration" -q` (includes [test_unified_intelligence_m18_3.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/tests/test_unified_intelligence_m18_3.py)) | **97 passed, 5 deselected, 3 warnings** in 58.49s (exit 0) |
| TypeScript check | `cd frontend && npx tsc --noEmit` | **Passed** (0 errors) |
| ESLint check | `cd frontend && npm run lint` | **Passed** (0 errors, 12 `<img>` warnings) |
| Production Next.js build | `cd frontend && npm run build` (`Next.js 16.5.2 (Turbopack)`) | **Passed** (22/22 static pages) |
| Playwright E2E suite | `cd frontend && npx playwright test e2e/milestone-18.3-unified.spec.ts e2e/milestone-18.2-tryon.spec.ts e2e/milestone-18.1-profile.spec.ts e2e/milestone-17.2-polish.spec.ts e2e/milestone-17.1-loop.spec.ts e2e/checkout-and-security-m16_2.spec.ts e2e/personalisation-engine.spec.ts --reporter=list` | **11 passed** in 59.7s (exit 0) |
