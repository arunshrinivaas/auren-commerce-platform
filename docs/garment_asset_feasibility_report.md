# AUREN Digital Human — Garment Asset Feasibility Report (Milestone 3)

**Date**: 2026-12-18  
**Selected Approved In-Stock Product**: **Stand Collar Twill Shirt** (`AUR-SH-002-STO-L`)  
**Script**: `experiments/digital-human-poc/build_shirt_asset.py`

---

## 1. Real AUREN Product & Construction Specification (from `auren_commerce.db`)

- **Product**: `Stand Collar Twill Shirt` (`slug: stand-collar-twill-shirt`, `approval_status: APPROVED`)
- **Variant Tested**: `AUR-SH-002-STO-L` · **Size L** · **Colour: Stone (`#d8d2c6`)** · **Stock: 12 units** · **Price: ₹5,900**
- **Fabric**: `100% brushed cotton twill (~210 gsm). Gentle machine wash at 30°C.`
- **Size L Construction Targets**:
  - Garment Chest: `114.0 cm`
  - Garment Waist: `108.0 cm`
  - Garment Hem: `112.0 cm`
  - Shoulder Seam: `47.5 cm`
  - Back Length: `74.0 cm`
  - Stand Collar Circumference: `41.5 cm`

---

## 2. 3D Asset Generation, Alignment & Collision/Draping Results

1. **Mesh Generation**: Built a size-specific 3D shirt torso + stand collar mesh (`1,440` vertices, `2,784` triangles) aligned to the fitted 18,439-vertex Meta MHR body (`mhr_identity_fitted.glb`), exported as `auren_shirt_fitted.glb` (`51,700` bytes) and combined scene `mhr_with_auren_shirt.glb` (`937,832` bytes).
2. **Collision Detection & Outward Relaxation**:
   - Queried nearest-body signed clearance via `scipy.spatial.cKDTree` against MHR body `vertex_normals`.
   - **Pre-relaxation body penetrations**: `239` vertices.
   - **Post-relaxation body penetrations** (pushed strictly outward along `body_normals` with `>= 5 mm` target clearance): **`18` vertices** (`92.5%` reduction).
   - **Mean fabric-to-body clearance**: **`17.51 mm`**.
3. **Visual Validation in Three.js**:
   - Front (`0°`): [m3_shirt_front.png](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m3_shirt_front.png)
   - Side (`90°`): [m3_shirt_side.png](file:///Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m3_shirt_side.png)

---

## 3. Honest Assessment & Limitations

- **What This Proves**: Size-specific AUREN garment dimensions can be aligned to a reconstructed MHR body and exported as lightweight `.glb` (`~52 KB`) with automated body-penetration resolution.
- **What Remains for Production Realism**:
  - The POC shirt mesh covers the torso and stand collar only (no set-in sleeves, cuff plackets, or collar button details yet).
  - Static outward normal relaxation does **not** simulate anisotropic woven twill drape, armhole creasing, or gravity folds; production-quality RTW garment assets should be pre-draped offline in **Blender** (against `lod1.fbx`) with baked normal maps and rigged sleeves, then loaded as `.glb` in Three.js.
