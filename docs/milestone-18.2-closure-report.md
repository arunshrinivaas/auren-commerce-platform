# AUREN — Milestone 18.2 Closure Report
## 3D Virtual Try-On & Garment Visualisation

**Status**: Complete  
**Date**: 2026-12-17  

---

## 1. Architecture & Files Changed

Milestone 18.2 implements AUREN's **3D Virtual Try-On & Garment Visualisation** experience without duplicating measurement tables, consent models, or visualisation persistence.

### Backend (`FastAPI` + `SQLAlchemy Async` + `SQLite`)
- [tryon.py (schemas)](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/schemas/tryon.py): Pydantic v2 contracts for body proportions, measurement provenance, camera estimate intake, try-on sessions, fit zones, and saved visualisations.
- [tryon_service.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/services/tryon_service.py):
  - Reuses `customer_measurement_profiles` (AES-256-GCM decrypted locally in-process via `MeasurementKeyRing.from_settings()` and never sent to any LLM) and `customer_consents` (`MEASUREMENT_STORAGE`, `CAMERA_PROPORTION_CAPTURE`).
  - Reuses `privacy_service.create_measurement_profile` / `update_measurement_profile` with `409 Conflict` overwrite guard when a `CAMERA_ESTIMATED` payload targets an existing `CUSTOMER_CONFIRMED` profile without `confirm_overwrite=True`.
  - Reuses `fit_service.recommend_fit` and `_infer_product_sizing_profile` for deterministic sizing.
  - Reuses `outfit_visualizations` (`OutfitVisualizationModel`) with `visual_style="3D_TRY_ON"` and strict `customer_id` ownership checks for save/list/delete.
- [tryon.py (router)](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/routers/tryon.py) & [\_\_init\_\_.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/app/commerce/routers/__init__.py): Registered `/api/v1/intelligence/tryon/*` endpoints (`GET /body-model`, `POST /camera-estimate`, `POST /confirm-measurements`, `POST /session`, `POST /save`, `GET /history`, `DELETE /{visualization_id}`).
- [test_tryon_m18_2.py](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/backend/tests/test_tryon_m18_2.py): Backend acceptance tests for consent gating, provenance promotion, overwrite guard, revocation, enquiry-only enforcement, unsupported 3D categories, and visualisation ownership isolation.

### Frontend (`Next.js App Router` + `Three.js` + `TypeScript`)
- [package.json](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/package.json): Added `three` and `@types/three`.
- [commerce.ts](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/types/commerce.ts) & [api-client.ts](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/lib/api-client.ts): Added M18.2 TypeScript interfaces and API client methods.
- [ThreeTryOnCanvas.tsx](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/components/tryon/ThreeTryOnCanvas.tsx): Interactive Three.js WebGL 3D body & proportional garment shell renderer with pointer drag rotation, `Front` / `Side` / `Rear` / `360° Spin` controls, wireframe markers for unmeasured body zones, fit-zone indicator rings, and an explicit 2D fallback when WebGL or 3D geometry is unavailable.
- [VirtualTryOnWorkspace.tsx](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/components/tryon/VirtualTryOnWorkspace.tsx) & [page.tsx](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/intelligence/tryon/page.tsx): Full `/intelligence/tryon` studio supporting product/colourway/size switching, deterministic fit zone analysis, manual measurement entry & confirmation, optional local `getUserMedia` camera capture gated behind `CAMERA_PROPORTION_CAPTURE`, and saved try-on history.
- [ProductPurchasePanel.tsx](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/components/product/ProductPurchasePanel.tsx) & [page.tsx (account)](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/app/account/page.tsx): Entry links to `/intelligence/tryon`.
- [milestone-18.2-tryon.spec.ts](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/frontend/e2e/milestone-18.2-tryon.spec.ts): Playwright E2E test suite.

---

## 2. Actual 3D Capabilities & Supported Garment Categories

- **Customer-Specific 3D Mannequin**: Scaled dynamically from decrypted customer proportions (`height_cm`, `shoulder_cm`, `chest_cm`, `waist_cm`, `hip_cm`, `inseam_cm`, `arm_length_cm`). Missing measurements are never invented; unmeasured zones are rendered in neutral wireframe and explicitly listed in `missing_fields`.
- **Supported 3D Proportional Archetypes (`PROPORTIONAL_SHELL`)**:
  - Tops & Outerwear: `TOPS_SHIRT`, `TOPS_TEE`, `TOPS_KNITWEAR`, `OUTERWEAR`, `UNDERWEAR_TOP`
  - Bottoms: `TROUSERS`, `DENIM`, `UNDERWEAR_BOTTOM`
  - Footwear: `FOOTWEAR_LOW`, `FOOTWEAR_BOOT`
  - Wearable Belt: `ACCESSORIES_BELT`
- **Unsupported Categories (`UNSUPPORTED_2D_ONLY`)**:
  - `Rituals` (skincare, hair styling, grooming tools, fragrance, body care) and non-garment `Accessories` (jewellery, bags, eyewear, leather objects) render a 2D editorial reference card with an explicit limitation notice.

---

## 3. Fit-Calculation Methodology & Limitations

- **Deterministic Fit Guidance**: Computed strictly in Python (`fit_service.recommend_fit` and `tryon_service._compute_fit_zones`) from customer measurements and AUREN size bounds, filtered to purchasable/in-stock variants. Enquiry-only products (`approval_status == "COMING_SOON"`) disable purchasable size recommendations (`suggested_size = null`) and keep the enquiry-only workflow.
- **Visual Approximation Boundary**: Every 3D view and saved record explicitly discloses that the Three.js scene renders a **proportional geometric shell** for fit orientation and **not** a cloth-physics, fabric-stretch, or pattern-drape simulation.
- **Camera Capture Boundary**: Browser `getUserMedia` runs locally without uploading video frames; without hardware camera access or permission, the UI gracefully falls back to manual measurement entry.

---

## 4. Verification Results

| Check | Scope / Command | Result |
|---|---|---|
| Backend pytest suite | `cd backend && PYTHONPATH=. .venv/bin/pytest -m "not integration" -q` (includes `test_tryon_m18_2.py` and `test_phase1_migrations.py`) | **95 passed, 5 deselected, 3 warnings** (exit 0) |
| TypeScript check | `cd frontend && npx tsc --noEmit` | **Passed** (0 errors) |
| ESLint check | `cd frontend && npm run lint` | **Passed** (0 errors, 12 `<img>` warnings) |
| Production Next.js build | `cd frontend && npm run build` (`Next.js 16.5.2 (Turbopack)`) | **Passed** (22/22 static pages) |
| Playwright E2E suite | `cd frontend && npx playwright test e2e/milestone-18.2-tryon.spec.ts e2e/milestone-18.1-profile.spec.ts e2e/milestone-17.2-polish.spec.ts e2e/milestone-17.1-loop.spec.ts e2e/checkout-and-security-m16_2.spec.ts e2e/personalisation-engine.spec.ts --reporter=list` | **10 passed** in 1.1m (exit 0) |
