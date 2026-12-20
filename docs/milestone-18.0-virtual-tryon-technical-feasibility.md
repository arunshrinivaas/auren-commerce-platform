# AUREN 18.0 — 3D Virtual Try-On Technical Feasibility

## 1. Capability Separation

1. **3D Body Avatar**: Parametric human torso/full-body mesh scaled by height, chest, waist, shoulder, and hip measurements (rotatable 360° in browser). **Feasible locally & free.**
2. **3D Garment Visualisation**: Category-matched `.glb`/procedural 3D garment shells (shirt, blouson, trouser, coat, crewneck) with colourway PBR material/albedo switching and size scaling. **Feasible locally & free.**
3. **Cloth Draping Simulation**: Real-time XPBD/XPcloth physics draping of multi-layer woven fabrics over arbitrary poses requires dedicated GPU compute or pre-simulated garment caches; **not accurate in free CPU-only browser mode** for Milestone 18.1.
4. **Physically Meaningful Fit Estimation**: Deterministic ease comparison (`garment_spec_cm - body_measurement_cm`) mapped to colour-coded fit zones (`Tight`, `Tailored`, `Relaxed`) on the 3D model. **Feasible locally & free.**

## 2. Candidate Technology Evaluation

| Candidate | Licence & Cost | Apple Silicon / Local Feasibility | GPU Requirement | Privacy | Visual / Fit Accuracy |
|---|---|---|---|---|---|
| **Three.js + `@react-three/fiber` + `@react-three/drei`** | MIT (Free) | Excellent (native WebGL in browser) | Standard browser GPU | 100% client-side | High for rotatable 3D avatar + `.glb` garment shells + colourway switching |
| **MediaPipe Pose Landmarker (`@mediapipe/tasks-vision`)** | Apache-2.0 (Free) | Runs in-browser via WebAssembly/WebGL | Optional WebGL delegate | 100% client-side (camera frames never leave device unless consented) | Moderate proportion estimation; requires customer confirmation against cm bounds |
| **Blender (Asset Authoring)** | GPL-3.0 (Free; currently not installed locally) | Runs natively on Apple Silicon `arm64` | Metal/CPU | Offline authoring only | Authoring tool for clean `.glb` base garment templates |
| **SMPL / SMPL-X** | Non-commercial / restrictive academic licence | Python/PyTorch | GPU recommended | Requires local inference | **Rejected for core commercial default** due to restrictive commercial licensing |

## 3. Recommended Phased 3D Architecture

- **Phase 1 (Local-First Free Stack)**: Browser-based **Three.js + React Three Fiber** rotatable 3D parametric mannequin driven by customer-confirmed measurements (AES-256-GCM decrypted only for sizing/avatar parameters) + category-matched 3D garment shells with live colourway (`#252522`, `#792F36`, `#EAE8E2`, `#111111`, etc.) and size switching (`S`/`M`/`L`/`XL`), plus optional client-side **MediaPipe** camera proportion capture (raw camera images never stored on server).
- **Phase 2 (Optional GPU / Pre-Baked Assets)**: Author `.glb` garment templates in Blender (`arm64` native) for higher-fidelity seams, collars, and lapels.
