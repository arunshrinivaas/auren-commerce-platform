# AUREN — Digital Human Local Proof of Concept (POC) Results

**POC Directory**: `experiments/digital-human-poc/`  
**Hardware**: MacBook Pro M2 (Apple Silicon `arm64`, CPU execution)  
**Date**: 2026-12-18

---

## 1. Executed POC Pipeline

All POC artifacts are isolated under `experiments/digital-human-poc/` with zero modifications to production customer records:

1. **Permitted Test Video (`create_sample_video.py`)**: Assembled `experiments/digital-human-poc/output/sample_guided_video.mp4` (`703,124` bytes, 88 frames at `720×960`, 15 fps) from AUREN's own permitted studio model photographs (`double-pleated-wool-trouser/front.jpg`, `angle.jpg`, `editorial.jpg`, and `fine-merino-crewneck/front.jpg`).
2. **Frame Extraction, Quality Gate & Pose Detection (`reconstruct_mhr_poc.py`)**:
   - Sampled 8 evenly-spaced frames via OpenCV (`cv2.VideoCapture`).
   - Ran **MediaPipe Pose Landmarker** (`models/pose_landmarker_lite.task`, `5.5 MB`, Apache 2.0) with `output_segmentation_masks=True`.
   - Frames `0, 12, 24, 37` (lower-body trouser crops) were automatically rejected (`pose_detected: false, valid: false`).
   - Frames `49, 62, 74, 87` (full/upper-body views) passed all quality gates (`lighting_score: 0.415–0.633`, `framing_score: 0.756–0.885`, `mean_visibility: 0.813–0.972`).
   - Median pose-derived estimates (calibrated to `height_cm = 179.0`):
     - `shoulder_joint_span_cm`: `38.33 cm`
     - `hip_joint_span_cm`: `20.67 cm`
     - `arm_length_cm`: `60.08 cm`
     - `inseam_cm`: `77.55 cm`
     - Segmentation chest width (clothed): `57.8–60.8 cm`
3. **Meta MHR Parametric Body Fitting & GLB Export**:
   - Loaded **Meta MHR (LOD 1)** (`18,439` vertices, `36,874` faces) on M2 CPU in `2.735s`.
   - Optimized MHR's 45-dimensional `identity_coeffs` via 24 steps of differentiable PyTorch Adam optimization in **`0.975s`**.
   - Applied customer appearance PBR material (`#c89673` Warm Medium, roughness `0.62`) and exported `experiments/digital-human-poc/output/mhr_reconstructed_human.glb` (`664,736` bytes).
4. **Three.js GLB Viewer & Appearance Controls (`viewer.html`)**:
   - Loaded `mhr_reconstructed_human.glb` via `GLTFLoader` + `OrbitControls`, verified `18,439` vertices in-browser, rotated to `90°`, and switched complexion live to `Warm Tan` (`#a7714e`).

---

## 2. Exported Mesh Evidence & Visual Verification

- **GLB Artifact**: `experiments/digital-human-poc/output/mhr_reconstructed_human.glb` (`664,736` bytes, `18,439` vertices, `36,874` triangles).
- **Metrics Artifact**: `experiments/digital-human-poc/output/poc_metrics.json`.
- **Captured Three.js Screenshots**:
  - Front view (`0°`, Warm Medium): [poc_mhr_front.png](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/poc_mhr_front.png)
  - Rotated profile (`90°`, Warm Tan): [poc_mhr_rotated_appearance.png](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/poc_mhr_rotated_appearance.png)

---

## 3. Phase 6 — Accuracy, Validation & Known Limitations

### Measured Mesh Output vs. Target Calibration

| Metric | Target / Reference | Fitted MHR Mesh Output | Error / Deviation | Notes |
|---|---|---|---|---|
| **Height** | `179.00 cm` | `177.78 cm` | `-1.22 cm` (`-0.7%`) | Converged within 24 Adam steps |
| **Shoulder Width** | `49.83 cm` (joint + soft-tissue est.) | `43.53 cm` | `-6.30 cm` | Regularization resisted extreme shoulder inflation |
| **Chest Circumference** | ~`98–102 cm` (typical size M/L) | `146.34 cm` | `+44–48 cm` | **Monocular depth ambiguity** (see below) |
| **Waist Circumference** | ~`82–86 cm` | `131.97 cm` | `+46–50 cm` | Unconstrained AP depth inflated torso Z |
| **Hip Circumference** | ~`97–100 cm` | `126.91 cm` | `+27–30 cm` | Unconstrained AP depth |
| **Inseam (approx)** | `77.55 cm` (MediaPipe) | `80.00 cm` | `+2.45 cm` | Derived from `0.45 * height` |

### Key Validation Findings (Why Production Requires Multi-View + Side Depth)
1. **Monocular Depth Ambiguity**: Fitting 45-dim MHR `identity_coeffs` using *only* front-view X-width allowed the optimizer to inflate front-to-back (Z) torso depth (`identity_coeffs_l2 = 17.18`), producing inflated chest/waist circumferences despite accurate height (`177.78 cm`). Production fitting **must** incorporate side-view (`90°`) depth constraints and stronger L2 shape priors.
2. **Clothed Silhouette Bias**: MediaPipe's segmentation mask on a knitwear-clothed model measured `57.8–60.8 cm` chest width (garment + ease), overestimating bare-body breadth. Guided capture should instruct fitted indoor attire and treat camera estimates as `CAMERA_ESTIMATED` until customer-confirmed.
3. **Arm-Isolation in Mesh Slicing**: Naive horizontal ConvexHull slicing in A-pose initially wrapped both arms (`201.56 cm` chest / `292.71 cm` waist); isolating torso vertices (`|x| <= 20.5 cm`) is mandatory for anthropometric circumference extraction.
4. **Apple Silicon Dependency Pin**: `pymomentum-core==0.1.116.post0` runs natively on M2 CPU (`39.2ms` inference at LOD 1) **only** with `torch>=2.7,<2.11` (verified on `torch==2.8.0`; fails on `torch==2.6.0` and `torch==2.16.0`).
