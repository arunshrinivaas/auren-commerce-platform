# AUREN — Milestone 18.5.2: Live MediaPipe + Meta MHR Integration Report

**Date**: 2026-12-18  
**Project Root**: `/Users/arun/Documents/Projects/AUREN - ECommerce`  
**Hardware**: MacBook Pro M2 (Apple Silicon `arm64`, CPU)

---

## 1. Architecture & Execution Flow

1. **Browser Capture & Quality Gate (`DigitalHumanCapturePanel.tsx`)**:
   - Captures `FRONT`, `LEFT_SIDE`, `RIGHT_SIDE`, `REAR`, and `TURNAROUND_360` frames via WebRTC `getUserMedia` + Canvas 2D (checking minimum luminance `>= 0.22`) or `Photo Fallback` image uploads.
   - Submits frames + `height_cm` with `AbortController` cancellation support to `POST /api/commerce/intelligence/tryon/reconstruct-from-video` (90s BFF proxy timeout for cold model startup).
2. **Consent, Ownership & Overwrite Guard (`tryon.py` / `tryon_service.py`)**:
   - Enforces `MEASUREMENT_STORAGE` and `CAMERA_PROPORTION_CAPTURE` consents (`403` if missing) and `409 Conflict` overwrite guard when validated measurements already exist.
3. **Persistent Isolated MHR + MediaPipe Worker (`reconstruction_engine.py` + `mhr_worker.py`)**:
   - Runs in `experiments/digital-human-poc/.venv` (`torch==2.8.0`, `pymomentum-core==0.1.116.post0`, `mediapipe==1.4.0`, `mhr` LOD 1), loading MHR (`18,439` vertices, `36,874` faces) and MediaPipe Pose Landmarker **once** in memory behind an `asyncio.Semaphore(1)` concurrency guard and `60s` timeout.
   - Cleanly shuts down during FastAPI `lifespan` exit (`backend/app/main.py`).
   - Returns `503` if worker unavailable, `504` on timeout, and `422` if pose landmarks fail or frames are invalid — never falling back to fabricated measurements.
4. **Measurement Integrity & Provenance (`tryon_service.py` + `fit_service.py`)**:
   - Extracted measurements are encrypted with AES-256-GCM (`privacy_service.py`) under `source="CAMERA_ESTIMATED"`, `is_validated=False`.
   - `POST /api/v1/intelligence/tryon/approve-reconstruction` records explicit customer approval (`is_validated=True`, `validated_at`) while **preserving `CAMERA_ESTIMATED` provenance** (never relabelling camera estimates as `CUSTOMER_CONFIRMED`).
   - Per-measurement confidence (`MeasurementConfidenceDetailOut`) excludes unvalidated profiles and low-confidence camera circumferences/breadth (`chest_cm`, `waist_cm`, `shoulder_cm`, `hip_cm` with confidence `< 0.85`) from `fit_service.recommend_fit`.
5. **Three.js Live `.glb` Viewer (`ThreeTryOnCanvas.tsx` + `GET /api/v1/intelligence/tryon/model.glb`)**:
   - Serves the customer's reconstructed MHR `.glb` with strict customer-ownership isolation (`404` for other customers).
   - `ThreeTryOnCanvas.tsx` loads the actual `.glb` via `GLTFLoader`, hides the procedural mannequin, and renders Front, 3/4, Side, Rear, and 360° orbit controls with live complexion adjustment.

---

## 2. Verification Results (Synthetic GT Live Path & Browser E2E)

| Check | Command / Scope | Result |
|---|---|---|
| **Backend Pytest (incl. Live MHR GT Integration)** | `cd backend && PYTHONPATH=. .venv/bin/pytest -m "not integration" -q` | **103 passed, 5 deselected** (`test_mhr_live_pipeline_m18_5_2.py` verified consent `403`, invalid frame `422`, 4-view synthetic GT reconstruction `18,439` verts, `model.glb` ownership `200`/`404`, `CAMERA_ESTIMATED` preservation on approval, and `fit_service` exclusion of low-confidence `chest_cm`) |
| **Frontend Static Checks & Build** | `cd frontend && npx tsc --noEmit && npm run lint && npm run build` | **0 TypeScript errors, 0 ESLint errors, Next.js production build succeeded** |
| **Playwright E2E (Live Server + BFF)** | `cd frontend && BACKEND_API_URL=http://127.0.0.1:8001 npx playwright test e2e/milestone-18.5.1-acceptance.spec.ts e2e/milestone-18.5-fit-and-ux.spec.ts e2e/milestone-18.2-tryon.spec.ts --reporter=list` | **4 passed (2.0m)**: end-to-end Photo Fallback upload → live MediaPipe + MHR `.glb` reconstruction → confidence table → customer approval → PDP fit gating → Three.js `Meta MHR Reconstructed Mesh · 18,439 vertices` rendering |

### Visual Evidence
- **Live Three.js Meta MHR `.glb` Rendering**: [m1852_live_mhr_threejs.png](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m1852_live_mhr_threejs.png)
- **Authenticated PDP Fit Gating**: [m1851_authenticated_pdp_fit.png](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m1851_authenticated_pdp_fit.png)

---

## 3. Distinction: Synthetic Validation vs. Real-Person Validation

- **Synthetic GT Validation (Complete)**: The synthetic MHR subject (`AUREN_GT_SUBJECT_01`) has been validated end-to-end through the live browser → BFF → FastAPI → MediaPipe → MHR → AES-256-GCM → Three.js `.glb` pipeline.
- **Real-Person Validation (Pending)**: Real adult volunteer accuracy remains **pending** until a consenting adult volunteer provides genuine multi-view video and independent tape measurements (`experiments/digital-human-poc/real_person_validate.py`). Production measurement accuracy is **not** claimed prior to real-person validation.
