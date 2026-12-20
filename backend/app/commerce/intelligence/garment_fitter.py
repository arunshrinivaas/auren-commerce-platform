"""Size-specific 3D garment asset fitter aligned to a customer's Meta MHR body GLB."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from app.commerce.intelligence.reconstruction_engine import (
    POC_PYTHON,
    STORAGE_MODELS_DIR,
    get_customer_reconstructed_glb_path,
)

# Real size-graded construction specifications (cm) for Stand Collar Twill Shirt
SHIRT_SPECS_BY_SIZE: dict[str, dict[str, float]] = {
    "S": {
        "garment_chest_cm": 104.0,
        "garment_waist_cm": 98.0,
        "garment_hem_cm": 102.0,
        "shoulder_seam_cm": 44.5,
        "back_length_cm": 71.0,
        "collar_circ_cm": 39.5,
    },
    "M": {
        "garment_chest_cm": 109.0,
        "garment_waist_cm": 103.0,
        "garment_hem_cm": 107.0,
        "shoulder_seam_cm": 46.0,
        "back_length_cm": 72.5,
        "collar_circ_cm": 40.5,
    },
    "L": {
        "garment_chest_cm": 114.0,
        "garment_waist_cm": 108.0,
        "garment_hem_cm": 112.0,
        "shoulder_seam_cm": 47.5,
        "back_length_cm": 74.0,
        "collar_circ_cm": 41.5,
    },
    "XL": {
        "garment_chest_cm": 120.0,
        "garment_waist_cm": 114.0,
        "garment_hem_cm": 118.0,
        "shoulder_seam_cm": 49.0,
        "back_length_cm": 75.5,
        "collar_circ_cm": 43.0,
    },
}

SHIRT_COLORS: dict[str, list[int]] = {
    "stone": [216, 210, 198, 255],
    "black": [31, 31, 29, 255],
}

SUPPORTED_GARMENT_SLUGS = {"stand-collar-twill-shirt"}


_GARMENT_SCRIPT = """
import json, sys
import numpy as np
from scipy.spatial import cKDTree
import trimesh

req = json.loads(sys.argv[1])
body_mesh = trimesh.load(req["body_glb"], force="mesh")
spec = req["spec"]
rgba = req["rgba"]
out_glb = req["out_glb"]

bv = body_mesh.vertices * 100.0
y_min = float(bv[:, 1].min())
h = float(bv[:, 1].max() - y_min)
bv_g = bv.copy()
bv_g[:, 1] -= y_min

# Shirt spans from back_length_cm below collar base up to collar base (~83.5% H)
y_collar = 0.835 * h
y_hem = max(0.42 * h, y_collar - float(spec["back_length_cm"]) * (h / 177.0) * 0.82)
n_rings = 28
n_ang = 48
ys = np.linspace(y_hem, y_collar, n_rings)
thetas = np.linspace(0, 2 * np.pi, n_ang, endpoint=False)

# Target garment circumference profile from size spec (hem -> waist -> chest -> upper)
c_hem = float(spec["garment_hem_cm"])
c_waist = float(spec["garment_waist_cm"])
c_chest = float(spec["garment_chest_cm"])

verts = []
for i, y in enumerate(ys):
    t = i / (n_rings - 1)
    band = (np.abs(bv_g[:, 1] - y) <= 2.4) & (np.abs(bv_g[:, 0]) <= 21.0)
    pts = bv_g[band]
    if len(pts) >= 6:
        rx_body = 0.5 * (pts[:, 0].max() - pts[:, 0].min())
        rz_body = 0.5 * (pts[:, 2].max() - pts[:, 2].min())
        zc_body = 0.5 * (pts[:, 2].max() + pts[:, 2].min())
    else:
        rx_body, rz_body, zc_body = 17.5, 13.0, 2.0

    # Interpolate target garment circumference at normalized height t
    if t < 0.35:
        target_c = c_hem + (c_waist - c_hem) * (t / 0.35)
    elif t < 0.72:
        target_c = c_waist + (c_chest - c_waist) * ((t - 0.35) / 0.37)
    else:
        target_c = c_chest * (1.0 - 0.14 * ((t - 0.72) / 0.28))

    # Ramanujan-approx ellipse scale to match target_c while preserving body aspect
    body_c = np.pi * (3 * (rx_body + rz_body) - np.sqrt(max(1e-4, (3 * rx_body + rz_body) * (rx_body + 3 * rz_body))))
    scale_r = max(1.03, target_c / max(20.0, body_c))
    rx = rx_body * scale_r + 0.6
    rz = rz_body * scale_r + 0.5

    drape_amp = 0.32 * ((1.0 - t) ** 2)
    for th in thetas:
        fold = drape_amp * np.sin(6.0 * th)
        x = (rx + fold) * np.cos(th)
        z = zc_body + (rz + fold) * np.sin(th)
        verts.append([x / 100.0, (y + y_min) / 100.0, z / 100.0])

collar_r = float(spec["collar_circ_cm"]) / (2 * np.pi)
for cy in [y_collar + 1.8, y_collar + 4.0]:
    for th in thetas:
        verts.append([
            (collar_r * np.cos(th)) / 100.0,
            (cy + y_min) / 100.0,
            (2.0 + collar_r * 0.92 * np.sin(th)) / 100.0,
        ])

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

body_verts = body_mesh.vertices
body_normals = body_mesh.vertex_normals
tree = cKDTree(body_verts)
dists, idxs = tree.query(shirt.vertices, k=1)
rel = shirt.vertices - body_verts[idxs]
signed_pre = np.einsum("ij,ij->i", rel, body_normals[idxs])
pre_pen = int((signed_pre < 0.0).sum())

adjusted = shirt.vertices.copy()
pen_mask = signed_pre < 0.005
push = np.clip(0.006 - signed_pre[pen_mask], 0.0, 0.05)
adjusted[pen_mask] += body_normals[idxs[pen_mask]] * push[:, None]
shirt.vertices = adjusted

dists2, idxs2 = tree.query(shirt.vertices, k=1)
rel2 = shirt.vertices - body_verts[idxs2]
signed_post = np.einsum("ij,ij->i", rel2, body_normals[idxs2])
post_pen = int((signed_post < 0.0).sum())

shirt.visual = trimesh.visual.TextureVisuals(
    material=trimesh.visual.material.PBRMaterial(
        name="AUREN_Stand_Collar_Twill",
        baseColorFactor=rgba,
        roughnessFactor=0.82,
        metallicFactor=0.02,
        doubleSided=True,
    )
)
shirt.export(out_glb)
print(json.dumps({
    "pre_penetrations": pre_pen,
    "post_penetrations": post_pen,
    "mean_clearance_mm": round(float(signed_post.mean() * 1000.0), 2),
}))
"""


async def build_customer_garment_glb(
    *,
    customer_id: str,
    product_slug: str,
    size: str = "M",
    color_name: str = "Stone",
) -> tuple[Path, dict[str, Any]] | None:
    if product_slug not in SUPPORTED_GARMENT_SLUGS:
        return None
    body_glb = get_customer_reconstructed_glb_path(customer_id)
    if body_glb is None or not POC_PYTHON.exists():
        return None

    size_key = size.upper() if size.upper() in SHIRT_SPECS_BY_SIZE else "M"
    color_key = color_name.lower() if color_name.lower() in SHIRT_COLORS else "stone"
    out_dir = STORAGE_MODELS_DIR / customer_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_glb = out_dir / f"garment_{product_slug}_{size_key}_{color_key}.glb"

    req = {
        "body_glb": str(body_glb),
        "spec": SHIRT_SPECS_BY_SIZE[size_key],
        "rgba": SHIRT_COLORS[color_key],
        "out_glb": str(out_glb),
    }
    proc = await asyncio.create_subprocess_exec(
        str(POC_PYTHON),
        "-c",
        _GARMENT_SCRIPT,
        json.dumps(req),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=20.0)
    if proc.returncode != 0 or not out_glb.exists():
        raise RuntimeError(
            f"Garment GLB generation failed: {stderr.decode('utf-8', errors='ignore')[-300:]}"
        )
    stats = json.loads(stdout.decode("utf-8").strip().splitlines()[-1])
    return out_glb, stats
