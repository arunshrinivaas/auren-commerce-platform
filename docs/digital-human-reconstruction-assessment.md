# AUREN — Digital Human Reconstruction: Technical Feasibility & Architecture Assessment

**Project Root**: `/Users/arun/Documents/Projects/AUREN - ECommerce`  
**Target Hardware Baseline**: MacBook Pro M2 (Apple Silicon `arm64`), Python 3.12.6, FastAPI + SQLAlchemy Async, Next.js 16 + React + TypeScript + Three.js  
**Date**: 2026-12-18

---

## 1. Phase 1 — Repository Audit (Current State)

Inspection of the existing AUREN Virtual Try-On stack (`docs/digital-human-feasibility-and-licensing.md`, `docs/digital-human-closure-report.md`, `frontend/components/tryon/*`, `backend/app/commerce/services/tryon_service.py`, `backend/app/commerce/services/privacy_service.py`, `backend/app/commerce/routers/tryon.py`, `backend/app/commerce/schemas/tryon.py`) establishes the following boundary between real, procedural, and simulated functionality:

| Layer | File(s) | Current Implementation | Classification |
|---|---|---|---|
| **Consent & Encrypted Storage** | `backend/app/commerce/services/privacy_service.py` | AES-256-GCM encrypted `customer_measurement_profiles`, `MEASUREMENT_STORAGE` & `CAMERA_PROPORTION_CAPTURE` consent enforcement, `409 Conflict` overwrite guard | **Real / Production-Ready** |
| **Deterministic Fit Engine** | `backend/app/commerce/services/tryon_service.py` (`_compute_fit_zones`) | Deterministic comparison of confirmed cm dimensions against product size tables | **Real / Production-Ready** |
| **Appearance Persistence** | `tryon_service.py`, `AppearanceStudioPanel.tsx` | Persists `complexion_hex`, `complexion_label`, `hair_style`, `hair_hex`, `source`, `is_confirmed` in `customer_personalisation_profiles.appearance_preferences_json` | **Real / Production-Ready** |
| **Guided Video Capture UI** | `frontend/components/tryon/DigitalHumanCapturePanel.tsx` | Real `getUserMedia` + Canvas luminance/colour sampler; falls back to manual/numeric defaults when camera or pose weights are absent; does **not** yet run 33-keypoint pose/silhouette fitting | **Partially Real (Camera/Luma Real; Pose/Dimension Extraction Simulated)** |
| **3D Human Body & Garment** | `frontend/components/tryon/ThreeTryOnCanvas.tsx` | Procedural `LatheGeometry` torso, sphere/cylinder head/limbs, procedural woven `CanvasTexture` garment shell | **Procedural Mannequin (Not Reconstructed Human)** |

---

## 2. Phase 2 — Technology & Licensing Evaluation

### A. Meta MHR (`facebookresearch/MHR`) & NVIDIA SOMA-X (`nvidia/SOMA-X`)
- **Identity & Shape Parameterisation**: Meta MHR cleanly decouples skeletal bone lengths from soft-tissue surface shape using **45 identity shape parameters**, **~204 pose parameters**, and **72 facial expression parameters**, with neural pose-dependent correctives and 7 Levels of Detail (**LOD 0–6**).
- **NVIDIA SOMA-X**: Unifies heterogeneous body representations (including `identity_model_type="mhr"`) onto a canonical **77-joint topology** and shared LBS/MLP corrective pipeline.
- **Three.js Integration**: MHR outputs `(vertices, faces)` directly exportable to binary **`.glb`** via `trimesh` (~665 KB at LOD 1, 18,439 vertices / 36,874 faces) and loadable in Three.js via `GLTFLoader`.
- **Apple Silicon M2 CPU Feasibility**: **Verified empirically.** `mhr` + `pymomentum-core==0.1.116.post0` (`macosx_15_0_arm64`) + `torch==2.8.0` runs natively on M2 CPU:
  - LOD 3 (4,899 verts / 9,794 faces): `0.53s` load, `51.6ms` forward pass.
  - LOD 1 (18,439 verts / 36,874 faces): `2.37s` load, `39.2ms` forward pass.
  - *Dependency Constraint Found*: `pymomentum-core==0.1.116.post0` requires `torch>=2.7,<2.11` (fails on `torch==2.16.0` because `torch.jit.script` was removed, and on `torch==2.6.0` because `torch.compiler.is_exporting` is missing).
- **Asset Size**: Full `assets.zip` extracts to ~4.5 GB (LOD 0 `2.5G`, LOD 1 `633M`, `mhr_model.pt` `664M`; production only needs LOD 1 or LOD 2 + `compact_v6_1.model`).
- **Verdict**: **Selected as AUREN's primary parametric human body representation** (Apache 2.0).

### B. Meta SAM 3D Body (`facebookresearch/sam-3d-body`)
- **Capability**: Single-image promptable 3D human mesh recovery outputting **MHR** parameters (body, hands, feet).
- **Single-Image & Multi-View Limitations**: Single RGB images suffer from monocular depth ambiguity and clothing occlusion; combining Front/Side/Rear views requires multi-view MHR `identity_coeffs` optimization across frames.
- **Licensing**: Distributed under the custom **SAM License** (non-OSI; permits commercial use subject to SAM License terms, **not** equivalent to Apache 2.0). Requires Hugging Face checkpoint download (e.g., DINOv3-based backbone).
- **Verdict**: **Optional future offline/GPU initializer**, not required for the local M2 baseline; MHR identity fitting from multi-view MediaPipe + silhouette constraints avoids heavy DINOv3 checkpoint overhead on CPU.

### C. Google MediaPipe Pose Landmarker (`@mediapipe/tasks-vision` / `mediapipe`)
- **Capability**: Runs in-browser (WebAssembly/WebGL) and on M2 Python CPU (`mediapipe==1.4.0`, `pose_landmarker_lite.task` 5.5 MB). Outputs **33 normalized 2D/3D landmarks**, **33 metric `worldLandmarks`** (hip-centered meters), landmark visibility scores, and optional **foreground segmentation masks** (`outputSegmentationMasks`).
- **Limitation**: 33 sparse skeletal landmarks **cannot** represent a complete human surface or directly measure chest/waist/hip circumferences; they must be paired with segmentation silhouettes and a parametric body model (MHR).
- **Verdict**: **Selected for browser/local frame quality validation, pose detection, and multi-view silhouette extraction** (Apache 2.0).

### D. NVIDIA GEM-X (`NVlabs/GEM-X` / `nvidia/GEM-X`)
- **Capability**: Monocular video whole-body 3D kinematics & global trajectory estimation outputting SOMA 77-joint motion.
- **Constraints**: Requires camera intrinsics / dynamic camera trajectory estimation; designed for GPU motion recovery & robot retargeting. Source code is Apache 2.0, while **model weights are governed by the NVIDIA Open Model License Agreement**.
- **Verdict**: **Rejected for AUREN's sizing/try-on pipeline** — computationally unnecessary for guided apparel capture and introduces heavier weight-licensing & GPU requirements.

### Licence & Commercial-Use Matrix

| Technology | Code Licence | Weights / Assets Licence | Commercial Ecommerce Use | Role in AUREN |
|---|---|---|---|---|
| **Meta MHR** | Apache 2.0 | Apache 2.0 (`LICENSE.txt`) | **Permitted** | **Primary 3D body model** |
| **MediaPipe Pose Landmarker** | Apache 2.0 | Apache 2.0 (`.task` bundle) | **Permitted** | **Frame validation, 33 keypoints & silhouette mask** |
| **Three.js** | MIT | N/A | **Permitted** | **Browser GLB viewer & orbit/appearance UI** |
| **NVIDIA SOMA-X** | Apache 2.0 | Backend-dependent | **Permitted** (with MHR) | Optional unified rig wrapper |
| **Meta SAM 3D Body** | SAM License | SAM License (custom, non-OSI) | Permitted under SAM License terms | Optional future initializer |
| **NVIDIA GEM-X** | Apache 2.0 | NVIDIA Open Model License | Conditional on NVIDIA terms | Not selected (overkill) |
| **SMPL / SMPL-X** | MPI Academic | MPI Non-Commercial | **Prohibited** without paid licence | **Excluded** |

---

## 3. Phase 3 — Concrete Reconstruction Pipeline Design

```text
Guided Smartphone Video (Front / Side / Rear / 360°)
  → 1. MediaPipe Pose Landmarker + Luma/Framing Gate (reject occluded/dim frames)
  → 2. Height Scale Calibration (customer-confirmed height_cm → px/cm scale per view)
  → 3. Multi-View Observations (Front breadth + Side AP depth + Rear consistency)
  → 4. Differentiable Meta MHR Fitting (optimize shared 45-dim identity_coeffs; pose per view)
  → 5. 3D Anthropometric Mesh Slicing (torso-isolated chest/waist/hip circumferences)
  → 6. Customer Review & Confirmation (409 guard + AES-256-GCM persistence)
  → 7. Personalised GLB Export (cm → m, customer complexion/hair material)
  → 8. Three.js GLTFLoader Rendering (same identity preserved across clothes/poses)
```

### Separation of Concerns (Identity Persistence Guarantee)
1. **Body Identity / Shape**: 45-dim MHR `identity_coeffs` — solved once per customer across all views and persisted; never re-invented per frame or garment.
2. **Body Pose & Articulation**: 204-dim MHR `model_parameters` — neutral A-pose/studio pose for fitting and viewing; independent of identity.
3. **Surface Geometry**: MHR LOD 1 mesh (`18,439` vertices, `36,874` faces) generated deterministically from `(identity_coeffs, pose)`.
4. **Skin & Appearance**: Customer-reviewed `complexion_hex` + `hair_style`/`hair_hex` applied to glTF PBR materials (`baseColorFactor`, `roughnessFactor`); never inferred as sensitive demographic traits.
5. **Facial Identity**: Generic neutral MHR craniofacial geometry (`face_expr_coeffs = 0`); no biometric face-mesh capture or facial recognition.
6. **Measurement Extraction**: Torso-isolated horizontal ConvexHull slicing on the fitted 3D MHR mesh (`y` bands at chest/waist/hip), cross-checked against customer-confirmed measurements.

---

## 4. Phase 4 — Garment Pipeline Feasibility

- **Garment Pattern & Asset Pipeline**: Category-specific 3D garment meshes should be authored as clean **`.glb` / `.gltf`** assets (via Blender or Marvelous Designer/CLO3D export) aligned to AUREN's canonical MHR rest pose (`lod1.fbx` reference rig).
- **Size-Dependent Geometry & Garment-to-Body Fitting**:
  - **Tier 1 (Immediate, Browser-Fast)**: Pre-simulated size-graded `.glb` garments (`S`, `M`, `L`, `XL`) rigged to the MHR skeleton (`lod1.fbx` joints) + vertex-normal push/collision offset against the customer's fitted MHR body mesh.
  - **Tier 2 (Offline Blender Cloth Simulation)**: For flagship RTW pieces, run offline Blender cloth simulation draped over representative MHR body archetypes, bake realistic folds/creases into normal maps + blendshapes, and export lightweight `.glb` (< 2 MB) for real-time Three.js rendering.
- **Browser Real-Time Simulation**: Full finite-element cloth physics in WebGL/JS at 60fps is fragile on mobile Safari; therefore **offline Blender simulation + lightweight runtime morph targets/skinning in Three.js** is the recommended production path.

---

## 5. Recommended Implementation Sequence & Effort

| Phase | Scope | Est. Engineering Effort |
|---|---|---|
| **1. Production MHR Service** | Package `mhr` (LOD 1/2 only, ~650 MB) in an isolated worker/service pinned to `torch==2.8.0` + `pymomentum-core>=0.1.115`, exposing `POST /tryon/reconstruct-glb` | 1.5 – 2 weeks |
| **2. Multi-View Capture & Regularized Fitting** | Wire browser `@mediapipe/tasks-vision` Front + Side silhouette/depth constraints into MHR `identity_coeffs` optimizer with strong L2 prior | 1.5 – 2 weeks |
| **3. Three.js GLB Loader & Rigged Garments** | Replace `ThreeTryOnCanvas.tsx` procedural `LatheGeometry` with `GLTFLoader` for customer MHR `.glb` + size-graded `.glb` garments | 2 – 3 weeks |
| **4. Blender Garment Asset Pipeline** | Author/grade `.glb` garments for the 10 approved Ready-to-Ship RTW SKUs with baked fabric normal maps | 2 – 3 weeks |
| **Total** | End-to-end production Digital Human + Garment Fitting | **7 – 10 weeks** |
