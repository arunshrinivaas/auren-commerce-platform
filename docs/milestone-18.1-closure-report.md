# AUREN — Milestone 18.1 Closure Report
## Customer Profile & Intelligence Foundation

**Status**: Complete  
**Date**: 2026-12-17  

---

## 1. Summary of Implemented Architecture

Milestone 18.1 establishes `/account` as the authoritative, inspectable, and editable **Customer Profile & Intelligence Dashboard** for AUREN, unifying customer preferences, encrypted body measurements, provenance tracking, and privacy consents.

### Backend (`FastAPI` + `SQLAlchemy Async` + `SQLite`)

1. **Migration `023_customer_profile_intelligence`** (`backend/app/commerce/migrations/runner.py`):
   - Extended `customer_personalisation_profiles` with 6 non-destructive columns:
     - `excluded_colors_json`
     - `preferred_materials_json`
     - `appearance_preferences_json`
     - `preferred_units`
     - `preferred_sizes_json`
     - `attribute_provenance_json`
   - Extended `customer_measurement_profiles` with 5 non-PII provenance columns (preserving AES-256-GCM encryption on measurement values):
     - `source` (`CUSTOMER_CONFIRMED` | `CAMERA_ESTIMATED` | `MANUAL_DRAFT`)
     - `is_validated`
     - `confidence`
     - `units`
     - `validated_at`
   - Verified on live `auren_commerce.db` with zero data loss:
     - `customer_personalisation_profiles`: **181 rows** preserved
     - `customer_measurement_profiles`: **86 rows** preserved
     - `customer_consents`: **292 rows** preserved

2. **Measurement Provenance, Consents & Overwrite Guard**:
   - Models & Schemas: `backend/app/commerce/models/privacy.py`, `backend/app/commerce/schemas/privacy.py`.
   - Service & Router: `backend/app/commerce/services/privacy_service.py`, `backend/app/commerce/routers/privacy.py`.
   - Added `CAMERA_PROPORTION_CAPTURE` consent type alongside `MEASUREMENT_STORAGE` and `BESPOKE_PRODUCTION`.
   - Added `MeasurementOverwriteGuardError` (`HTTP 409`) preventing `CAMERA_ESTIMATED` payloads from silently overwriting existing `CUSTOMER_CONFIRMED` measurements unless `confirm_overwrite=True` is explicitly provided.

3. **Personalisation Profile, Provenance & Recommendation Integration**:
   - Models & Schemas: `backend/app/commerce/models/personalisation.py`, `backend/app/commerce/schemas/personalisation.py` (`AttributeProvenanceOut`).
   - Service: `backend/app/commerce/services/personalisation_service.py`.
   - Computes profile completeness percentage, confirmed vs. inferred attribute counts, and per-attribute provenance (`source`, `confidence`, `updated_at`, `editable`).
   - Integrates `excluded_colors` filtering, `preferred_materials` / `preferred_fits` scoring boosts, and `personalisation_consent` revocation enforcement into recommendation scoring and explainability.

### Frontend (`Next.js App Router` + `TypeScript`)

1. **Types & API Client**:
   - `frontend/types/commerce.ts` (`PersonalisationProfile`, `MeasurementProfile`, `AttributeProvenance`).
   - `frontend/lib/api-client.ts` (`updatePersonalisationProfile` and related account/privacy calls).

2. **Profile Intelligence Dashboard**:
   - `frontend/components/account/ProfileIntelligenceDashboard.tsx` integrated into `frontend/app/account/page.tsx`.
   - Covers all 8 sections: Personal Information, Body Profile & Measurements, Style & Materials, Colour & Appearance, Shopping & Budget, Preferred Sizes by Category, Lifestyle & Occasions, and Personalisation & Privacy Controls, with attribute provenance and completeness indicators.

---

## 2. Verification Results

All checks below passed with zero failures:

| Check | Command / Scope | Result |
|---|---|---|
| Backend unit & API suite | `cd backend && PYTHONPATH=. .venv/bin/pytest -m "not integration" -q` (includes `test_phase1_migrations.py` and `test_profile_intelligence_m18_1.py`) | **93 passed, 5 deselected, 3 warnings** (exit 0) |
| TypeScript check | `cd frontend && npx tsc --noEmit` | **Passed** (0 errors) |
| ESLint check | `cd frontend && npm run lint` | **Passed** (0 errors, 11 `<img>` warnings) |
| Production Next.js build | `cd frontend && npm run build` (`Next.js 16.5.2 (Turbopack)`) | **Passed** (21/21 static pages) |
| Playwright E2E regression suite | `cd frontend && npx playwright test e2e/milestone-18.1-profile.spec.ts e2e/milestone-17.2-polish.spec.ts e2e/milestone-17.1-loop.spec.ts e2e/checkout-and-security-m16_2.spec.ts e2e/personalisation-engine.spec.ts --reporter=list` | **9 passed** in 42.6s (exit 0) |

---

## 3. Known Boundaries & Next Steps

- **Camera Proportion Capture UI**: Milestone 18.1 implements the `CAMERA_PROPORTION_CAPTURE` consent type, measurement provenance (`CAMERA_ESTIMATED` vs. `CUSTOMER_CONFIRMED`), and the `409` overwrite-guard API/UI contract. Live browser camera / MediaPipe proportion capture is reserved for **Milestone 18.2 (3D Virtual Try-On & Camera Fit)**.
