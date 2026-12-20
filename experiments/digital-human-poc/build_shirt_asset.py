"""Real AUREN Shirt 3D Garment Asset Preparation, Alignment & Collision/Draping Test.

Target Approved In-Stock Product:
- Name: Stand Collar Twill Shirt (Size L, Stone #d8d2c6, SKU AUR-SH-002-STO-L)
- Fabric: 100% brushed cotton twill
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
import trimesh

POC_DIR = Path(__file__).resolve().parent
OUT_DIR = POC_DIR / "output"

# Real AUREN Size L Shirt Construction Dimensions (cm -> m)
SHIRT_SIZE_L_SPEC_CM = {
    "sku": "AUR-SH-002-STO-L",
    "product_name": "Stand Collar Twill Shirt",
    "color_name": "Stone",
    "color_hex": "#d8d2c6",
    "fabric": "100% brushed cotton twill (~210 gsm)",
    "size": "L",
    "garment_chest_cm": 114.0,
    "garment_waist_cm": 108.0,
    "garment_hem_cm": 112.0,
    "shoulder_seam_cm": 47.5,
    "back_length_cm": 74.0,
    "collar_circ_cm": 41.5,
}


def build_shirt_mesh_aligned(body_mesh: trimesh.Trimesh) -> tuple[trimesh.Trimesh, dict]:
    bv = body_mesh.vertices * 100.0  # cm
    h = float(bv[:, 1].max() - bv[:, 1].min())
    y_min = float(bv[:, 1].min())
    bv_g = bv.copy()
    bv_g[:, 1] -= y_min

    # Shirt spans from hip/upper-thigh hem (~47% H) up to collar base (~83.5% H)
    y_hem = 0.465 * h
    y_collar = 0.835 * h
    n_rings = 28
    n_ang = 48

    # Derive body torso ellipse radii at each ring and add tailored garment ease
    ys = np.linspace(y_hem, y_collar, n_rings)
    thetas = np.linspace(0, 2 * np.pi, n_ang, endpoint=False)

    verts = []
    for i, y in enumerate(ys):
        t = i / (n_rings - 1)
        band = (np.abs(bv_g[:, 1] - y) <= 2.2) & (np.abs(bv_g[:, 0]) <= 21.0)
        pts = bv_g[band]
        if len(pts) >= 6:
            rx_body = 0.5 * (pts[:, 0].max() - pts[:, 0].min())
            rz_body = 0.5 * (pts[:, 2].max() - pts[:, 2].min())
            zc_body = 0.5 * (pts[:, 2].max() + pts[:, 2].min())
        else:
            rx_body, rz_body, zc_body = 17.5, 13.0, 2.0

        # Tailored twill ease (2.2 cm radial ease at chest/waist, tapering at stand collar)
        ease = 2.4 * (1.0 - 0.55 * (t ** 3))
        rx = rx_body + ease
        rz = rz_body + ease * 0.9
        # Subtle gravity drape fold wave near hem
        drape_amp = 0.35 * ((1.0 - t) ** 2)
        for th in thetas:
            fold = drape_amp * np.sin(6.0 * th)
            x = (rx + fold) * np.cos(th)
            z = zc_body + (rz + fold) * np.sin(th)
            verts.append([x / 100.0, (y + y_min) / 100.0, z / 100.0])

    # Add stand collar (+4.2 cm above y_collar)
    collar_r = SHIRT_SIZE_L_SPEC_CM["collar_circ_cm"] / (2 * np.pi)
    for cy in [y_collar + 1.8, y_collar + 4.0]:
        for th in thetas:
            verts.append(
                [
                    (collar_r * np.cos(th)) / 100.0,
                    (cy + y_min) / 100.0,
                    (2.0 + collar_r * 0.92 * np.sin(th)) / 100.0,
                ]
            )

    verts_arr = np.array(verts, dtype=np.float64)
    total_rings = n_rings + 2
    faces = []
    for r in range(total_rings - 1):
        for a in range(n_ang):
            a_next = (a + 1) % n_ang
            v0 = r * n_ang + a
            v1 = r * n_ang + a_next
            v2 = (r + 1) * n_ang + a_next
            v3 = (r + 1) * n_ang + a
            faces.append([v0, v2, v1])
            faces.append([v0, v3, v2])

    shirt = trimesh.Trimesh(vertices=verts_arr, faces=np.array(faces), process=True)

    # Collision check & outward relaxation against MHR body surface via cKDTree
    body_verts = body_mesh.vertices
    body_normals = body_mesh.vertex_normals
    tree = cKDTree(body_verts)
    dists, idxs = tree.query(shirt.vertices, k=1)
    # Signed clearance: > 0 means outside body, < 0 means inside/penetrating
    rel = shirt.vertices - body_verts[idxs]
    signed_clearance_pre = np.einsum("ij,ij->i", rel, body_normals[idxs])
    pre_penetrations = int((signed_clearance_pre < 0.0).sum())

    # Resolve any penetrations strictly outward along body_normals[idxs] with >= 5mm clearance
    adjusted = shirt.vertices.copy()
    pen_mask = signed_clearance_pre < 0.004
    push = np.clip(0.005 - signed_clearance_pre[pen_mask], 0.0, 0.04)
    adjusted[pen_mask] += body_normals[idxs[pen_mask]] * push[:, None]
    shirt.vertices = adjusted

    dists2, idxs2 = tree.query(shirt.vertices, k=1)
    rel2 = shirt.vertices - body_verts[idxs2]
    signed_clearance_post = np.einsum("ij,ij->i", rel2, body_normals[idxs2])
    post_penetrations = int((signed_clearance_post < 0.0).sum())
    mean_clearance_mm = float(signed_clearance_post.mean() * 1000.0)

    shirt.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(
            name="AUREN_Stand_Collar_Twill_Stone",
            baseColorFactor=[216, 210, 198, 255],
            roughnessFactor=0.82,
            metallicFactor=0.02,
            doubleSided=True,
        )
    )
    stats = {
        "shirt_spec": SHIRT_SIZE_L_SPEC_CM,
        "shirt_vertices": int(len(shirt.vertices)),
        "shirt_faces": int(len(shirt.faces)),
        "pre_relaxation_penetrations": pre_penetrations,
        "post_relaxation_penetrations": post_penetrations,
        "mean_clearance_mm": round(mean_clearance_mm, 2),
    }
    return shirt, stats


def main() -> None:
    body_path = OUT_DIR / "mhr_identity_fitted.glb"
    body_mesh = trimesh.load(str(body_path), force="mesh")
    shirt, stats = build_shirt_mesh_aligned(body_mesh)

    shirt_glb = OUT_DIR / "auren_shirt_fitted.glb"
    shirt.export(str(shirt_glb))

    # Combined scene (MHR body + fitted AUREN shirt) for visual validation
    scene = trimesh.Scene([body_mesh, shirt])
    combined_glb = OUT_DIR / "mhr_with_auren_shirt.glb"
    scene.export(str(combined_glb))

    stats["shirt_glb_bytes"] = int(shirt_glb.stat().st_size)
    stats["combined_glb_bytes"] = int(combined_glb.stat().st_size)
    (OUT_DIR / "shirt_feasibility_metrics.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
