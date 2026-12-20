# AUREN — Digital Human Milestone 2: Multi-View Identity Fitting & Validation Report

**Date**: 2026-12-18  
**Hardware**: MacBook Pro M2 (Apple Silicon `arm64`, CPU)  
**Outputs**:
- `experiments/digital-human-poc/output/mhr_identity_fitted.glb` (`664,728` bytes, `18,439` vertices, `36,874` faces)
- `experiments/digital-human-poc/output/fitting_metrics.json`

---

## 1. Audit of the Prior Single-View POC (`reconstruct_mhr_poc.py`)

| Question | Code-Level Evidence |
|---|---|
| **Were the 45 identity coefficients optimised, predicted, or left at defaults?** | Optimised from `torch.zeros(1, 45)` via 24 steps of `Adam(lr=0.12)` (`identity_coeffs_l2 = 17.1823` in `poc_metrics.json`); `pose_params` (204) and `expr_coeffs` (72) were fixed at zero. |
| **What objective function was used?** | Scalar L2 loss on total mesh height `h`, smooth-softmax shoulder X-width `sh_w` at `82% H`, smooth-softmax chest X-width `ch_w` at `72% H`, plus `0.05 * mean(identity_coeffs**2)`. |
| **Were silhouette masks compared?** | **No.** `res.segmentation_masks` was sampled at a single chest row (`seg_chest_width_cm`) for logging only. |
| **Were pose landmarks compared?** | **No.** MediaPipe landmarks were collapsed into a single `shoulder_joint_span_cm` heuristic, never reprojected against MHR's `skel_state[:, :, :3]`. |
| **Were front, side and rear views jointly fitted?** | **No.** Only 3 front scalar targets were used, causing severe monocular depth inflation (`chest_circumference_cm: 146.34`, `waist_circumference_cm: 131.97`). |
| **Was camera perspective calibrated?** | **No.** Only a 2D orthographic `px_per_cm` ratio from `ank_y - nose_y`. |
| **Were multiple frames contributing to one shared identity?** | Only indirectly via median of 4 frames' `shoulder_joint_span_cm`; no joint per-frame camera/pose optimization. |
| **Was the model merely posed or genuinely personalised?** | Weakly constrained: height converged (`177.78 cm` vs `179.0 cm`), while torso depth was unconstrained. |

---

## 2. Multi-View Identity Fitting Pipeline (`multiview_identity_fitter.py`)

- **Shared Identity Parameters**: `identity_coeffs` (45-dim) and global `scale_param` (1-dim) shared across all views (`front`, `side_left`, `rear`, `side_right`).
- **Per-View Camera Parameters**: Per-view `yaw_params[v]` and camera translation `(cam_tx[v], cam_ty[v], cam_tz[v])` optimized separately from identity.
- **Combined Differentiable Loss** (75 Adam steps, `5.695s` total on M2 CPU):
  1. **Height & Scale Calibration Loss**: `12.0 * ((h_cm - target_height_cm) / 4.0) ** 2`.
  2. **2D Landmark Reprojection Loss**: `1.5 * mean((vis * (proj_2d(MHR_joints) - mp_2d) / 100.0) ** 2)` across 13 mapped joints (`c_head`, `l/r_uparm`, `l/r_lowarm`, `l/r_wrist`, `l/r_upleg`, `l/r_lowleg`, `l/r_foot`).
  3. **Silhouette Contour Scanline Loss**: `3.5 * mean_scanlines(((w_pred - w_gt)/40)^2 + 0.25*((c_pred - c_gt)/40)^2)` across 18 vertical scanlines per view (`front` + `rear` constrain X-breadth; `side_left` + `side_right` constrain Z-depth).
  4. **Multi-View Consistency & Yaw Drift Loss**: `0.2 * mean((yaw_params - yaw_init) ** 2)`.
  5. **Body-Shape Regularization**: `0.01 * mean(identity_coeffs ** 2) + 0.25 * (scale_param - 1.0) ** 2`.
- **Convergence**: Total loss decreased from `89.4015` (step 0) → `47.8475` (step 22) → `12.4149` (step 74); silhouette loss dropped from `25.5376` → `3.4105`.

---

## 3. Ground-Truth Validation (`AUREN_GT_SUBJECT_01`)

Permitted synthetic MHR subject (`gt_subject.glb`) with non-zero ground-truth `identity_coeffs` (`[0.85, -0.55, 0.45, -0.35, 0.30, -0.25, 0...]`), rendered across `front`, `side_left`, `rear`, `side_right` (`640×800`, `f=1100px`) and 24-frame turnaround video.

| Measurement | Ground Truth (cm) | 4-View Fitted (cm) | Signed Error (cm) | Abs Error (cm) | Rel Error (%) | Manual Tape Needed? |
|---|---:|---:|---:|---:|---:|---|
| **Height** | 172.67 | 172.59 | -0.08 | 0.08 | 0.05% | Customer-provided calibration |
| **Hip Circumference** | 110.00 | 111.31 | +1.31 | 1.31 | 1.19% | Recommended for tailored trousers |
| **Arm Length** | 52.68 | 50.98 | -1.70 | 1.70 | 3.23% | Optional |
| **Inseam** | 83.17 | 80.49 | -2.68 | 2.68 | 3.22% | Recommended for bespoke hemming |
| **Waist Circumference** | 118.15 | 125.99 | +7.84 | 7.84 | 6.64% | **Yes — required** |
| **Shoulder Width** | 52.09 | 41.24 | -10.85 | 10.85 | 20.83% | **Yes — required** |
| **Chest Circumference** | 119.13 | 144.54 | +25.41 | 25.41 | 21.33% | **Yes — required** |

> **Why chest & shoulder errors remain elevated**: In A-pose, the upper arms/axillae sit near the `|x| <= 20.5 cm` torso slice boundary at `72% H`, inflating `ConvexHull` chest perimeter, while MediaPipe's `uparm` landmark sits medial to the deltoid surface. **Customer-confirmed measurements must remain the authoritative sizing source.**

---

## 4. Robustness Test Results

| Scenario | Valid Views | Height Err (cm) | Waist Err (cm) | Hip Err (cm) | Inseam Err (cm) | Observation |
|---|---:|---:|---:|---:|---:|---|
| **4-View Baseline** | 4/4 | 0.08 | 7.84 | **1.31** | 2.68 | Best overall hip & height stability |
| **Dim Lighting (45%)** | 4/4 | 0.33 | 9.57 | 3.05 | 1.83 | MediaPipe still detected pose cleanly |
| **Angle Deviation (±8°)** | 4/4 | — | — | — | — | Absorbed by per-view `yaw_params` optimization |
| **Partial Lower Occlusion (22%)** | 4/4 | 0.35 | 13.55 | 8.03 | 2.05 | Waist/hip error increases when ankle landmarks are occluded |
| **Clothed Dilation (+15px)** | 4/4 | 0.35 | 16.91 | 13.03 | 2.00 | Knitwear/outerwear silhouette dilation directly inflates waist/hip |
| **Front-Only (Incomplete)** | **1/4** | 0.44 | **19.26** | **20.71** | 2.23 | **Unreliable**: dropping side/rear views explodes hip error from `1.31 cm` to `20.71 cm` |

---

## 5. Visual Validation (Three.js GLB Rendering)

- **Ground-Truth Reference (Front)**: [front.png](file:///Users/arun/Documents/Projects/AUREN%20-%20ECommerce/experiments/digital-human-poc/output/gt_dataset/views/front.png)
- **Fitted MHR GLB — Front (`0°`)**: [m2_fitted_front.png](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m2_fitted_front.png)
- **Fitted MHR GLB — Side (`90°`)**: [m2_fitted_side.png](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m2_fitted_side.png)
- **Fitted MHR GLB — Rear (`180°`)**: [m2_fitted_rear.png](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m2_fitted_rear.png)
