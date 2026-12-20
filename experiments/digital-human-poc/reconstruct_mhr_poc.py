"""Executable Local POC: Guided Video -> MediaPipe Pose -> Meta MHR Fitting -> GLB Export."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
import numpy as np
from scipy.spatial import ConvexHull
import torch
import trimesh

POC_DIR = Path(__file__).resolve().parent
MHR_REPO = POC_DIR / "mhr_repo"
OUT_DIR = POC_DIR / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Ensure MHR loads assets from mhr_repo/assets
os.chdir(MHR_REPO)
if str(MHR_REPO) not in sys.path:
    sys.path.insert(0, str(MHR_REPO))

from mhr.mhr import MHR  # noqa: E402


def slice_circumference_cm(
    verts_cm: np.ndarray, y_target: float, band: float = 1.8, max_abs_x: float = 20.5
) -> float:
    mask = (np.abs(verts_cm[:, 1] - y_target) <= band) & (np.abs(verts_cm[:, 0]) <= max_abs_x)
    pts = verts_cm[mask][:, [0, 2]]
    if len(pts) < 8:
        return 0.0
    hull = ConvexHull(pts)
    # hull.area in 2D scipy ConvexHull is the perimeter!
    return float(hull.area)


def slice_width_cm(verts_cm: np.ndarray, y_target: float, band: float = 1.8) -> float:
    mask = np.abs(verts_cm[:, 1] - y_target) <= band
    pts = verts_cm[mask]
    if len(pts) < 4:
        return 0.0
    return float(pts[:, 0].max() - pts[:, 0].min())


def extract_video_frames_and_pose(video_path: Path, model_path: Path, target_height_cm: float) -> dict:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    sample_indices = np.linspace(0, max(0, total_frames - 1), 8, dtype=int)

    base_opts = mp_python.BaseOptions(model_asset_path=str(model_path))
    opts = mp_vision.PoseLandmarkerOptions(
        base_options=base_opts,
        running_mode=mp_vision.RunningMode.IMAGE,
        output_segmentation_masks=True,
        num_poses=1,
    )

    frame_reports = []
    valid_ratios = []

    with mp_vision.PoseLandmarker.create_from_options(opts) as landmarker:
        for idx in sample_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ok, frame_bgr = cap.read()
            if not ok:
                continue
            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
            luma = float(gray.mean() / 255.0)

            mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
            res = landmarker.detect(mp_img)

            if not res.pose_landmarks:
                frame_reports.append(
                    {
                        "frame_idx": int(idx),
                        "lighting_score": round(luma, 3),
                        "pose_detected": False,
                        "valid": False,
                    }
                )
                continue

            lms = res.pose_landmarks[0]
            vis = float(np.mean([lm.visibility for lm in lms]))
            ys = [lm.y for lm in lms if lm.visibility > 0.4]
            framing = float(max(ys) - min(ys)) if ys else 0.0

            # Compute pixel shoulder span relative to nose-to-ankle span
            l_sh, r_sh = lms[11], lms[12]
            l_hip, r_hip = lms[23], lms[24]
            l_ank, r_ank = lms[27], lms[28]
            l_wr = lms[15]

            ank_y = 0.5 * (l_ank.y + r_ank.y)
            nose_y = lms[0].y
            body_px_h = max(0.15, ank_y - nose_y)
            # Nose-to-ankle is ~89% of full standing height
            px_per_cm = (body_px_h / 0.89) / target_height_cm

            sh_px = abs(l_sh.x - r_sh.x) * (frame_rgb.shape[1] / frame_rgb.shape[0])
            hip_px = abs(l_hip.x - r_hip.x) * (frame_rgb.shape[1] / frame_rgb.shape[0])
            arm_px = np.hypot(l_sh.x - l_wr.x, l_sh.y - l_wr.y)
            inseam_px = max(0.05, ank_y - 0.5 * (l_hip.y + r_hip.y))

            # Optional segmentation width at chest & waist
            seg_chest_cm = None
            if res.segmentation_masks:
                seg = res.segmentation_masks[0].numpy_view()
                chest_y_px = int(np.clip((0.5 * (l_sh.y + l_hip.y)) * seg.shape[0], 0, seg.shape[0] - 1))
                row = seg[chest_y_px] > 0.5
                if row.sum() > 10:
                    xs = np.where(row)[0]
                    chest_w_norm = (xs.max() - xs.min()) / seg.shape[1] * (frame_rgb.shape[1] / frame_rgb.shape[0])
                    seg_chest_cm = float(chest_w_norm / px_per_cm)

            is_valid = luma >= 0.35 and vis >= 0.55 and framing >= 0.45
            frame_reports.append(
                {
                    "frame_idx": int(idx),
                    "lighting_score": round(luma, 3),
                    "framing_score": round(framing, 3),
                    "mean_visibility": round(vis, 3),
                    "pose_detected": True,
                    "seg_chest_width_cm": round(seg_chest_cm, 1) if seg_chest_cm else None,
                    "valid": is_valid,
                }
            )
            if is_valid:
                valid_ratios.append(
                    {
                        "shoulder_joint_span_cm": float(sh_px / px_per_cm),
                        "hip_joint_span_cm": float(hip_px / px_per_cm),
                        "arm_length_cm": float(arm_px / px_per_cm),
                        "inseam_cm": float(inseam_px / px_per_cm),
                    }
                )

    cap.release()
    return {
        "total_frames": total_frames,
        "sampled_frames": len(frame_reports),
        "valid_frames": len(valid_ratios),
        "frames": frame_reports,
        "median_estimates": {
            k: round(float(np.median([r[k] for r in valid_ratios])), 2)
            for k in (valid_ratios[0].keys() if valid_ratios else [])
        },
    }


def fit_mhr_to_targets(target_height_cm: float, target_shoulder_cm: float, target_chest_w_cm: float) -> dict:
    t0 = time.perf_counter()
    mhr = MHR.from_files(device=torch.device("cpu"), lod=1)
    load_s = time.perf_counter() - t0

    identity_coeffs = torch.zeros(1, 45, requires_grad=True)
    pose_params = torch.zeros(1, 204)
    expr_coeffs = torch.zeros(1, 72)

    optimizer = torch.optim.Adam([identity_coeffs], lr=0.12)

    t_fit0 = time.perf_counter()
    for _ in range(24):
        optimizer.zero_grad()
        verts, _ = mhr(identity_coeffs, pose_params, expr_coeffs)
        v = verts[0]  # (18439, 3) in cm
        y_min = v[:, 1].min()
        y_max = v[:, 1].max()
        h = y_max - y_min

        # Differentiable band width at shoulder (~82% H) & chest (~72% H)
        sh_y = y_min + 0.82 * h
        ch_y = y_min + 0.72 * h
        sh_w_mask = torch.sigmoid(1.5 - torch.abs(v[:, 1] - sh_y))
        ch_w_mask = torch.sigmoid(1.5 - torch.abs(v[:, 1] - ch_y))

        # Smooth max/min X via weighted softmax for differentiability
        sh_x_max = (v[:, 0] * torch.softmax(v[:, 0] * 0.5 + (sh_w_mask - 1.0) * 10.0, dim=0)).sum()
        sh_x_min = (v[:, 0] * torch.softmax(-v[:, 0] * 0.5 + (sh_w_mask - 1.0) * 10.0, dim=0)).sum()
        sh_w = sh_x_max - sh_x_min

        ch_x_max = (v[:, 0] * torch.softmax(v[:, 0] * 0.5 + (ch_w_mask - 1.0) * 10.0, dim=0)).sum()
        ch_x_min = (v[:, 0] * torch.softmax(-v[:, 0] * 0.5 + (ch_w_mask - 1.0) * 10.0, dim=0)).sum()
        ch_w = ch_x_max - ch_x_min

        loss = (
            ((h - target_height_cm) ** 2) * 1.0
            + ((sh_w - target_shoulder_cm) ** 2) * 0.8
            + ((ch_w - target_chest_w_cm) ** 2) * 0.8
            + 0.05 * (identity_coeffs ** 2).mean()
        )
        loss.backward()
        optimizer.step()

    fit_s = time.perf_counter() - t_fit0

    with torch.no_grad():
        verts_final, _ = mhr(identity_coeffs, pose_params, expr_coeffs)
    verts_cm = verts_final[0].cpu().numpy()
    faces = mhr.character.mesh.faces

    # Ground the mesh at y = 0 and scale cm -> meters for glTF/Three.js
    y_min_cm = float(verts_cm[:, 1].min())
    y_max_cm = float(verts_cm[:, 1].max())
    height_cm = y_max_cm - y_min_cm
    verts_cm_grounded = verts_cm.copy()
    verts_cm_grounded[:, 1] -= y_min_cm

    measured = {
        "height_cm": round(height_cm, 2),
        "shoulder_width_cm": round(slice_width_cm(verts_cm_grounded, 0.82 * height_cm), 2),
        "chest_circumference_cm": round(slice_circumference_cm(verts_cm_grounded, 0.72 * height_cm), 2),
        "waist_circumference_cm": round(slice_circumference_cm(verts_cm_grounded, 0.58 * height_cm), 2),
        "hip_circumference_cm": round(slice_circumference_cm(verts_cm_grounded, 0.49 * height_cm), 2),
        "inseam_approx_cm": round(0.45 * height_cm, 2),
    }

    verts_m = verts_cm_grounded / 100.0
    mesh = trimesh.Trimesh(vertices=verts_m, faces=faces, process=False)
    # Apply customer-adjustable appearance PBR material (Warm Medium #c89673)
    mesh.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(
            name="AUREN_MHR_Complexion",
            baseColorFactor=[200, 150, 115, 255],
            roughnessFactor=0.62,
            metallicFactor=0.02,
        )
    )
    glb_path = OUT_DIR / "mhr_reconstructed_human.glb"
    mesh.export(str(glb_path))

    return {
        "model": "Meta MHR (facebookresearch/MHR, Apache 2.0)",
        "lod": 1,
        "vertices": int(verts_m.shape[0]),
        "faces": int(faces.shape[0]),
        "load_time_s": round(load_s, 3),
        "fit_time_s": round(fit_s, 3),
        "glb_path": str(glb_path),
        "glb_size_bytes": int(glb_path.stat().st_size),
        "measured_from_mesh_cm": measured,
        "identity_coeffs_l2": round(float(identity_coeffs.detach().norm().item()), 4),
    }


def main() -> None:
    video_path = OUT_DIR / "sample_guided_video.mp4"
    mp_model_path = POC_DIR / "models/pose_landmarker_lite.task"
    target_height_cm = 179.0

    pose_summary = extract_video_frames_and_pose(video_path, mp_model_path, target_height_cm)
    est = pose_summary["median_estimates"]
    # Calibrate shoulder surface breadth from joint span (+ ~11cm deltoid soft tissue)
    target_shoulder_cm = (est.get("shoulder_joint_span_cm", 34.0) + 11.5)
    target_chest_w_cm = target_shoulder_cm * 0.76

    mhr_summary = fit_mhr_to_targets(target_height_cm, target_shoulder_cm, target_chest_w_cm)

    report = {
        "target_calibration_height_cm": target_height_cm,
        "mediapipe_pose_summary": pose_summary,
        "mhr_reconstruction": mhr_summary,
    }
    metrics_path = OUT_DIR / "poc_metrics.json"
    metrics_path.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
