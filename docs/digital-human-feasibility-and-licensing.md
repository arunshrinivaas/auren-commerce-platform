# AUREN — Digital Human Technical Feasibility & Licensing Assessment

**Status**: Approved Architecture Baseline  
**Date**: 2026-12-17  

---

## 1. Licensing & Commercial Compliance

| Component | License / Source | Commercial Ecommerce Eligibility | Decision |
|---|---|---|---|
| **Three.js** (`three`, `@types/three`) | MIT License | **Permitted** | **Selected** for WebGL 3D Digital Human & garment rendering |
| **Browser WebRTC / Canvas 2D** (`getUserMedia`, `CanvasRenderingContext2D`) | Standard W3C Browser APIs | **Permitted** | **Selected** for local-only guided video capture, lighting/framing validation & complexion sampling |
| **SMPL / SMPL-X** | MPI Academic Non-Commercial License | **Prohibited** without paid commercial license | **Rejected** — no non-commercial meshes bundled |
| **AUREN Product Photography** (`frontend/public/images/...`) | AUREN-owned catalogue assets | **Permitted** | **Selected** for garment texture & colourway mapping |
| **AUREN Privacy & Profile Backend** | First-party FastAPI + AES-256-GCM SQLite | **Permitted** | **Reused** (`customer_measurement_profiles`, `customer_personalisation_profiles`, `customer_consents`) |

---

## 2. Technical Feasibility on Local-First Apple Silicon Stack

1. **Guided Video Capture (Primary) + Photo Fallback**:
   - Captures Front, Side, Rear, and 360-degree turnaround frames locally in the browser via `getUserMedia({ video })` (with a deterministic local sample/photo fallback when hardware camera permission is unavailable).
   - Validates height calibration (`height_cm`), frame lighting luminance (`min_luminance` check), and body framing/visibility before extracting proportional ratios.
   - Video frames never leave the client device; only extracted numeric cm estimates and non-sensitive visible complexion hex/tone values are submitted upon explicit `CAMERA_PROPORTION_CAPTURE` consent.
2. **Measurement Extraction & Provenance**:
   - Extracted estimates are saved with `source="CAMERA_ESTIMATED"` and `is_validated=False`.
   - Customer review and explicit confirmation promotes them to `source="CUSTOMER_CONFIRMED"` (`is_validated=True`), protected by the existing `409 Conflict` overwrite guard.
3. **Appearance Estimation & Manual Adjustment**:
   - Samples visible skin-tone luminance/hex from permitted video/photo frames under validated lighting, strictly for visual Digital Human rendering (never inferring or labelling sensitive identity, ethnicity, or demographic traits).
   - Persisted only after customer review in `customer_personalisation_profiles.appearance_preferences_json` (`complexion_hex`, `complexion_tone`, `undertone_note`, `hair_style`, `hair_hex`, `appearance_source`).
4. **Personalised 3D Human & Garment Asset Fitting**:
   - Replaces the primitive cylinder mannequin with an articulated, anatomically proportioned 3D human figure driven by customer-confirmed dimensions and customer-approved appearance.
   - Maps actual AUREN product photography textures and colourways onto category-specific 3D garment meshes with deterministic fit-zone ease (`fit_zones`) and interactive **Before (Baseline) vs. After (Personalised Digital Human + Fitted Garment)** comparison.

---

## 3. Explicit Technical Limitations

- **Cloth Physics**: Real-time finite-element cloth simulation (wrinkle dynamics, fabric stretch under tension) is not simulated; garments use proportional tailored 3D meshes mapped with AUREN product textures and deterministic size-chart fit zones.
- **On-Device Pose**: In environments without a physical webcam or MediaPipe WASM weights, the capture studio validates framing/lighting on uploaded photos or provides a clearly labeled local calibration fallback so manual measurement & appearance confirmation remain uninterrupted.
