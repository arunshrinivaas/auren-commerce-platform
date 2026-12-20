"""Generate a permitted multi-view ground-truth test subject from Meta MHR.

Produces:
- output/gt_dataset/gt_subject.glb
- output/gt_dataset/gt_measurements.json
- output/gt_dataset/views/{front,side_left,rear,side_right}.png
- output/gt_dataset/gt_turnaround_video.mp4
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import ConvexHull
import torch
import trimesh

POC_DIR = Path(__file__).resolve().parent
MHR_REPO = POC_DIR / "mhr_repo"
GT_DIR = POC_DIR / "output/gt_dataset"
VIEWS_DIR = GT_DIR / "views"
VIEWS_DIR.mkdir(parents=True, exist_ok=True)

os.chdir(MHR_REPO)
if str(MHR_REPO) not in sys.path:
    sys.path.insert(0, str(MHR_REPO))

from mhr.mhr import MHR  # noqa: E402


def slice_circumference_cm(verts_cm: np.ndarray, y_target: float, band: float = 1.8, max_abs_x: float = 20.5) -> float:
    mask = (np.abs(verts_cm[:, 1] - y_target) <= band) & (np.abs(verts_cm[:, 0]) <= max_abs_x)
    pts = verts_cm[mask][:, [0, 2]]
    if len(pts) < 8:
        return 0.0
    return float(ConvexHull(pts).area)


def slice_width_cm(verts_cm: np.ndarray, y_target: float, band: float = 1.8) -> float:
    mask = np.abs(verts_cm[:, 1] - y_target) <= band
    pts = verts_cm[mask]
    if len(pts) < 4:
        return 0.0
    return float(pts[:, 0].max() - pts[:, 0].min())


def compute_anthropometrics_cm(verts_cm: np.ndarray, skel_cm: np.ndarray) -> dict[str, float]:
    y_min = float(verts_cm[:, 1].min())
    y_max = float(verts_cm[:, 1].max())
    h = y_max - y_min
    vg = verts_cm.copy()
    vg[:, 1] -= y_min

    # Isolate torso vertices using skeleton shoulder-joint X bounds (excludes outstretched arms)
    torso_half_x = 0.88 * float(0.5 * abs(skel_cm[75, 0] - skel_cm[39, 0]))
    # Shoulder width at deltoid level (~82% H)
    shoulder_w = slice_width_cm(vg, 0.82 * h)
    # Chest, waist, hip circumferences (skeleton-isolated torso, below axilla crease at 0.69 H)
    chest_c = slice_circumference_cm(vg, 0.69 * h, max_abs_x=torso_half_x)
    waist_c = slice_circumference_cm(vg, 0.58 * h, max_abs_x=torso_half_x)
    hip_c = slice_circumference_cm(vg, 0.49 * h, max_abs_x=torso_half_x * 1.1)

    # Inseam: hip joint Y minus ankle joint Y (left/right average)
    hip_y = 0.5 * (skel_cm[2, 1] + skel_cm[18, 1])
    ank_y = 0.5 * (skel_cm[4, 1] + skel_cm[20, 1])
    inseam = float(hip_y - ank_y)

    # Arm length: upperarm -> elbow -> wrist 3D path
    l_arm = float(
        np.linalg.norm(skel_cm[75] - skel_cm[76]) + np.linalg.norm(skel_cm[76] - skel_cm[78])
    )
    r_arm = float(
        np.linalg.norm(skel_cm[39] - skel_cm[40]) + np.linalg.norm(skel_cm[40] - skel_cm[42])
    )
    return {
        "height_cm": round(h, 2),
        "shoulder_width_cm": round(shoulder_w, 2),
        "chest_circumference_cm": round(chest_c, 2),
        "waist_circumference_cm": round(waist_c, 2),
        "hip_circumference_cm": round(hip_c, 2),
        "inseam_cm": round(inseam, 2),
        "arm_length_cm": round(0.5 * (l_arm + r_arm), 2),
    }


def render_perspective_mesh(
    verts_m: np.ndarray,
    faces: np.ndarray,
    yaw_rad: float,
    width: int = 640,
    height: int = 800,
    focal_px: float = 1100.0,
    cam_dist_m: float = 3.1,
    cam_y_m: float = 0.90,
    base_rgb: tuple[int, int, int] = (198, 148, 114),
) -> tuple[np.ndarray, np.ndarray]:
    """Fast painter's-algorithm perspective renderer for clean synthetic studio views + binary mask."""
    c, s = np.cos(yaw_rad), np.sin(yaw_rad)
    rot = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float32)
    v_rot = verts_m @ rot.T

    # Camera space: camera at (0, cam_y_m, +cam_dist_m) looking toward -Z
    v_cam = v_rot.copy()
    v_cam[:, 1] -= cam_y_m
    v_cam[:, 2] = cam_dist_m - v_cam[:, 2]  # depth > 0

    z = np.maximum(v_cam[:, 2], 0.2)
    u = focal_px * (v_cam[:, 0] / z) + width / 2.0
    v_px = -focal_px * (v_cam[:, 1] / z) + height / 2.0

    # Face normals & lighting
    tri = v_rot[faces]
    e1 = tri[:, 1] - tri[:, 0]
    e2 = tri[:, 2] - tri[:, 0]
    normals = np.cross(e1, e2)
    norms = np.linalg.norm(normals, axis=1, keepdims=True) + 1e-8
    normals = normals / norms

    light_dir = np.array([0.35, 0.55, 0.75], dtype=np.float32)
    light_dir /= np.linalg.norm(light_dir)
    shade = np.clip(0.38 + 0.62 * np.maximum(0.0, normals @ light_dir), 0.25, 1.0)

    # Sort faces back-to-front by centroid depth
    face_z = v_cam[faces, 2].mean(axis=1)
    order = np.argsort(-face_z)

    img = np.full((height, width, 3), (242, 238, 231), dtype=np.uint8)
    mask = np.zeros((height, width), dtype=np.uint8)

    pts_2d = np.stack([u, v_px], axis=1)
    for fi in order:
        poly = pts_2d[faces[fi]].round().astype(np.int32)
        sh = float(shade[fi])
        # BGR for OpenCV
        color_bgr = (
            int(np.clip(base_rgb[2] * sh, 0, 255)),
            int(np.clip(base_rgb[1] * sh, 0, 255)),
            int(np.clip(base_rgb[0] * sh, 0, 255)),
        )
        cv2.fillConvexPoly(img, poly, color_bgr, lineType=cv2.LINE_AA)
        cv2.fillConvexPoly(mask, poly, 255)

    return img, mask


def main() -> None:
    torch.manual_seed(42)
    mhr = MHR.from_files(device=torch.device("cpu"), lod=1)

    # Construct a realistic, distinct, non-zero ground-truth subject identity
    gt_identity = torch.zeros(1, 45)
    gt_identity[0, 0] = 0.85   # stature / build component
    gt_identity[0, 1] = -0.55
    gt_identity[0, 2] = 0.45
    gt_identity[0, 3] = -0.35
    gt_identity[0, 4] = 0.30
    gt_identity[0, 5] = -0.25

    pose = torch.zeros(1, 204)
    expr = torch.zeros(1, 72)

    with torch.no_grad():
        verts, skel = mhr(gt_identity, pose, expr)

    verts_cm = verts[0].cpu().numpy()
    skel_cm = skel[0, :, :3].cpu().numpy()
    faces = mhr.character.mesh.faces

    # Ground at y = 0
    y_min = float(verts_cm[:, 1].min())
    verts_cm_g = verts_cm.copy()
    verts_cm_g[:, 1] -= y_min
    skel_cm_g = skel_cm.copy()
    skel_cm_g[:, 1] -= y_min

    gt_meas = compute_anthropometrics_cm(verts_cm_g, skel_cm_g)
    verts_m = verts_cm_g / 100.0

    # Export GT GLB
    gt_mesh = trimesh.Trimesh(vertices=verts_m, faces=faces, process=False)
    gt_mesh.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(
            name="GT_Subject",
            baseColorFactor=[198, 148, 114, 255],
            roughnessFactor=0.62,
            metallicFactor=0.02,
        )
    )
    gt_mesh.export(str(GT_DIR / "gt_subject.glb"))

    # Render canonical views & 360 turnaround video
    canonical = {
        "front": 0.0,
        "side_left": np.pi / 2.0,
        "rear": np.pi,
        "side_right": 3.0 * np.pi / 2.0,
    }
    for name, yaw in canonical.items():
        img, msk = render_perspective_mesh(verts_m, faces, yaw)
        cv2.imwrite(str(VIEWS_DIR / f"{name}.png"), img)
        cv2.imwrite(str(VIEWS_DIR / f"{name}_mask.png"), msk)

    video_path = GT_DIR / "gt_turnaround_video.mp4"
    writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"mp4v"), 12, (640, 800))
    for k in range(24):
        yaw = (2.0 * np.pi * k) / 24.0
        img, _ = render_perspective_mesh(verts_m, faces, yaw)
        writer.write(img)
    writer.release()

    payload = {
        "subject_id": "AUREN_GT_SUBJECT_01",
        "camera_intrinsics": {
            "width": 640,
            "height": 800,
            "focal_px": 1100.0,
            "cam_dist_m": 3.1,
            "cam_y_m": 0.90,
        },
        "gt_identity_coeffs": gt_identity[0].tolist(),
        "ground_truth_measurements_cm": gt_meas,
    }
    (GT_DIR / "gt_measurements.json").write_text(json.dumps(payload, indent=2))
    print(json.dumps(gt_meas, indent=2))


if __name__ == "__main__":
    main()
