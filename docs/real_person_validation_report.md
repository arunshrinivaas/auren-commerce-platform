# AUREN Digital Human — Milestone 3: Real-Person Validation & Body Reconstruction Accuracy Report

**Date**: 2026-12-18  
**Status**: **Technical Improvements & Consent Workflow Complete · Real-Person Volunteer Capture Pending**

---

## 1. Real-Person Validation Workflow Status & Explicit Blocker

An isolated, consented validation workflow has been implemented and verified in `experiments/digital-human-poc/`:
- **Workflow Script**: `experiments/digital-human-poc/real_person_validate.py`
- **Consent & Tape Manifest Template**: `experiments/digital-human-poc/volunteer_manifest.template.json`

### Enforced Safeguards
1. **Explicit Consent Gate**: Rejects processing (`PermissionError`) unless `consent_signed: true`.
2. **Facial Identity Protection**: Tracks `face_identity_consent` separately (default `false`); never stores facial identity embeddings or production customer records.
3. **8-Measurement Tape Protocol**: Supports `shoulder_width_cm`, `chest_circumference_cm`, `waist_circumference_cm`, `hip_circumference_cm`, `neck_circumference_cm`, `arm_length_cm`, `inseam_cm`, and `thigh_circumference_cm`.
4. **Verified Blocker**: Executing `real_person_validate.py volunteer_manifest.template.json` returns `"status": "PENDING_VOLUNTEER_CAPTURE"` because no consented adult volunteer multi-view video or independent tape measurements are present in this workspace. **No real-person measurements or volunteer footage were fabricated.**

---

## 2. Root-Cause Investigation: Chest Circumference Error

In Milestone 2, `chest_circumference_cm` showed a `+25.41 cm` (`21.33%`) error (`144.54 cm` vs `119.13 cm`). Inspection of the MHR mesh geometry revealed two root causes:
1. **Axilla / Arm-Root Overlap**: Slicing at `0.72 * H` with a fixed `|x| <= 20.5 cm` box included inner upper-arm/deltoid vertices near the armpit crease. Moving the sternum plane to `0.69 * H` and isolating torso vertices dynamically via skeleton shoulder-joint X bounds (`0.88 * half_shoulder_joint_span`) eliminated arm contamination.
2. **Higher-Mode Shape Depth Inflation**: Uniform `0.01` L2 regularization allowed higher PCA shape modes (`6..44`) to inflate anterior-posterior chest Z-depth (`+9.04 cm` deeper than GT) when absorbing 2D silhouette width. Introducing spectral regularization (`mode_weights` linearly scaling `1.0 -> 4.0` across modes `0..44`) constrained unrealistic depth inflation without any hardcoded measurement offsets.

---

## 3. Updated Ground-Truth Validation (`AUREN_GT_SUBJECT_01`, Post-Fix)

| Measurement | Ground Truth (cm) | Reconstructed (cm) | Abs Error (cm) | Rel Error (%) | Confidence | Manual Tape Required? |
|---|---:|---:|---:|---:|---|---|
| **Height** | 172.67 | 172.58 | 0.09 | 0.05% | **HIGH** | Calibration input |
| **Arm Length** | 52.68 | 50.85 | 1.83 | 3.47% | **HIGH** | Optional |
| **Inseam** | 83.17 | 80.28 | 2.89 | 3.47% | **HIGH** | Recommended |
| **Waist Circumference** | 110.51 | 106.60 | 3.91 | 3.54% | **LOW** | **Yes — excluded from auto-sizing** |
| **Hip Circumference** | 103.49 | 97.27 | 6.22 | 6.01% | **LOW** | **Yes — excluded from auto-sizing** |
| **Chest Circumference** | 106.66 | 117.50 | 10.84 | 10.16% | **LOW** | **Yes — excluded from auto-sizing** |
| **Shoulder Width** | 52.09 | 41.43 | 10.66 | 20.46% | **LOW** | **Yes — excluded from auto-sizing** |

- **Policy Enforced**: `HIGH_RISK_MANUAL_TAPE_REQUIRED` in `real_person_validate.py` and AUREN production (`tryon_service.py`) keeps **customer-confirmed measurements authoritative** and excludes camera-estimated chest, waist, shoulder, neck, and thigh measurements from automatic sizing.

---

## 4. Appearance & Visual Identity Separation

- Verified in `experiments/digital-human-poc/viewer.html`: complexion (`Fair Neutral`, `Warm Medium`, `Warm Tan`, `Deep Espresso`), PBR roughness, and wireframe inspection modify glTF material properties only, leaving MHR `identity_coeffs` and body proportions completely unchanged.

---

## 5. Known Limitations

1. **Real-Person Volunteer Validation Pending**: Quantitative error bounds above are measured on synthetic `AUREN_GT_SUBJECT_01`; real adult volunteer accuracy under indoor smartphone video remains unverified until consented volunteer footage and tape measurements are supplied.
2. **Shoulder & Chest Precision**: Single-pose A-pose silhouette fitting still shows `10.66 cm` shoulder and `10.84 cm` chest error; manual tape confirmation remains mandatory.
