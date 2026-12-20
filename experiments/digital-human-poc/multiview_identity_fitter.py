"""Multi-View Meta MHR Identity Fitting & Validation Suite (Milestone 2)."""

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
import torch
import trimesh

POC_DIR = Path(__file__).resolve().parent
MHR_REPO = POC_DIR / "mhr_repo"
GT_DIR = POC_DIR / "output/gt_dataset"
OUT_DIR = POC_DIR / "output"

os.chdir(MHR_REPO)
if str(MHR_REPO) not in sys.path:
    sys.path.insert(0, str(MHR_REPO))

from mhr.mhr import MHR  # noqa: E402
from generate_gt_dataset import compute_anthropometrics_cm, render_perspective_mesh  # noqa: E402

# 1-to-1 mapping: (MediaPipe landmark idx, MHR skeleton joint idx)
MP_TO_MHR_JOINTS = [
    (0, 113),   # nose -> c_head
    (11, 75),   # l_shoulder -> l_uparm
    (12, 39),   # r_shoulder -> r_uparm
    (13, 76),   # l_elbow -> l_lowarm
    (14, 40),   # r_elbow -> r_lowarm
    (15, 78),   # l_wrist -> l_wrist
    (16, 42),   # r_wrist -> r_wrist
    (23, 2),    # l_hip -> l_upleg
    (24, 18),   # r_hip -> r_upleg
    (25, 3),    # l_knee -> l_lowleg
    (26, 19),   # r_knee -> r_lowleg
    (27, 4),    # l_ankle -> l_foot
    (28, 20),   # r_ankle -> r_foot
]
MP_IDXS = [p[0] for p in MP_TO_MHR_JOINTS]
MHR_IDXS = [p[1] for p in MP_TO_MHR_JOINTS]


def extract_view_observations(
    views: list[dict],
    mp_model_path: Path,
) -> list[dict]:
    """Run MediaPipe Pose Landmarker + segmentation on each view image."""
    base_opts = mp_python.BaseOptions(model_asset_path=str(mp_model_path))
    opts = mp_vision.PoseLandmarkerOptions(
        base_options=base_opts,
        running_mode=mp_vision.RunningMode.IMAGE,
        output_segmentation_masks=True,
        num_poses=1,
    )

    obs = []
    with mp_vision.PoseLandmarker.create_from_options(opts) as landmarker:
        for v in views:
            img_bgr = v["img_bgr"]
            h, w = img_bgr.shape[:2]
            img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            luma = float(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY).mean() / 255.0)
            mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
            res = landmarker.detect(mp_img)

            if not res.pose_landmarks:
                obs.append({"name": v["name"], "valid": False, "luma": luma, "reason": "no_pose"})
                continue

            lms = res.pose_landmarks[0]
            vis = np.array([lms[i].visibility for i in MP_IDXS], dtype=np.float32)
            pts_px = np.array([[lms[i].x * w, lms[i].y * h] for i in MP_IDXS], dtype=np.float32)

            if res.segmentation_masks:
                seg = (res.segmentation_masks[0].numpy_view() > 0.5).astype(np.uint8) * 255
            else:
                seg = v.get("fallback_mask", np.zeros((h, w), dtype=np.uint8))

            if v.get("dilate_mask_px", 0) > 0:
                k = v["dilate_mask_px"]
                kernel = np.ones((k, k), np.uint8)
                seg = cv2.dilate(seg, kernel, iterations=1)

            # Extract silhouette scanline bounds [y_px, u_min, u_max] across body height
            ys_fg = np.where(seg.sum(axis=1) > 0)[0]
            if len(ys_fg) < 20:
                obs.append({"name": v["name"], "valid": False, "luma": luma, "reason": "empty_mask"})
                continue

            y_top, y_bot = int(ys_fg.min()), int(ys_fg.max())
            scan_ys = np.linspace(y_top + 0.12 * (y_bot - y_top), y_bot - 0.08 * (y_bot - y_top), 18).astype(int)
            scanlines = []
            for sy in scan_ys:
                xs = np.where(seg[sy] > 0)[0]
                if len(xs) >= 4:
                    scanlines.append((float(sy), float(xs.min()), float(xs.max())))

            obs.append(
                {
                    "name": v["name"],
                    "valid": True,
                    "luma": round(luma, 3),
                    "mean_vis": round(float(vis.mean()), 3),
                    "yaw_init": float(v["yaw_init"]),
                    "pts_2d": pts_px,
                    "vis": vis,
                    "scanlines": scanlines,
                    "y_top": float(y_top),
                    "y_bot": float(y_bot),
                    "width": w,
                    "height": h,
                }
            )
    return obs


def fit_multiview_mhr(
    mhr: MHR,
    observations: list[dict],
    target_height_cm: float,
    intrinsics: dict,
    steps: int = 75,
) -> dict:
    """Jointly optimize shared 45-dim MHR identity_coeffs across multiple views."""
    valid_obs = [o for o in observations if o.get("valid")]
    if not valid_obs:
        raise RuntimeError("No valid pose/silhouette observations for fitting.")

    f_px = float(intrinsics["focal_px"])
    cx = float(intrinsics["width"]) / 2.0
    cy = float(intrinsics["height"]) / 2.0
    cam_dist_init = float(intrinsics["cam_dist_m"])
    cam_y_init = float(intrinsics["cam_y_m"])

    # Shared across all views
    identity_coeffs = torch.zeros(1, 45, requires_grad=True)
    scale_param = torch.tensor([1.0], requires_grad=True)

    # Per-view camera yaw & translation (separate from shared identity)
    n_views = len(valid_obs)
    yaw_params = torch.tensor([o["yaw_init"] for o in valid_obs], dtype=torch.float32, requires_grad=True)
    cam_tz = torch.full((n_views,), cam_dist_init, dtype=torch.float32, requires_grad=True)
    cam_ty = torch.full((n_views,), cam_y_init, dtype=torch.float32, requires_grad=True)
    cam_tx = torch.zeros((n_views,), dtype=torch.float32, requires_grad=True)

    pose_base = torch.zeros(1, 204)
    expr_base = torch.zeros(1, 72)

    # Spectral regularization: higher shape modes penalized more strongly to prevent depth inflation
    mode_weights = torch.linspace(1.0, 4.0, 45).unsqueeze(0)
    opt = torch.optim.Adam(
        [
            {"params": [identity_coeffs], "lr": 0.08},
            {"params": [scale_param], "lr": 0.008},
            {"params": [yaw_params, cam_tx, cam_ty, cam_tz], "lr": 0.012},
        ]
    )

    t0 = time.perf_counter()
    loss_history = []

    for step in range(steps):
        opt.zero_grad()
        verts_raw, skel_raw = mhr(identity_coeffs, pose_base, expr_base)
        v_cm = verts_raw[0]  # (18439, 3)
        j_cm = skel_raw[0, MHR_IDXS, :3]  # (13, 3)

        y_min = v_cm[:, 1].min()
        y_max = v_cm[:, 1].max()
        h_cm = (y_max - y_min) * scale_param

        # Ground at y=0 in metres
        v_m = (v_cm - torch.tensor([0.0, 1.0, 0.0]) * y_min) * (scale_param / 100.0)
        j_m = (j_cm - torch.tensor([0.0, 1.0, 0.0]) * y_min) * (scale_param / 100.0)

        # 1. Height & scale calibration loss (strong anchor to known customer height)
        loss_height = ((h_cm - target_height_cm) / 4.0) ** 2

        # 2. Spectral body-shape regularization
        loss_reg = 0.03 * (mode_weights * (identity_coeffs ** 2)).mean() + 0.3 * ((scale_param - 1.0) ** 2)

        loss_lm_total = torch.tensor(0.0)
        loss_sil_total = torch.tensor(0.0)

        for idx_v, ob in enumerate(valid_obs):
            yaw = yaw_params[idx_v]
            c, s = torch.cos(yaw), torch.sin(yaw)
            rot = torch.stack(
                [
                    torch.stack([c, torch.tensor(0.0), s]),
                    torch.stack([torch.tensor(0.0), torch.tensor(1.0), torch.tensor(0.0)]),
                    torch.stack([-s, torch.tensor(0.0), c]),
                ]
            )

            # Rotate vertices & joints into view camera frame
            v_rot = v_m @ rot.T
            j_rot = j_m @ rot.T

            vx = v_rot[:, 0] - cam_tx[idx_v]
            vy = v_rot[:, 1] - cam_ty[idx_v]
            vz = torch.clamp(cam_tz[idx_v] - v_rot[:, 2], min=0.4)

            u_v = f_px * (vx / vz) + cx
            p_v = -f_px * (vy / vz) + cy

            jx = j_rot[:, 0] - cam_tx[idx_v]
            jy = j_rot[:, 1] - cam_ty[idx_v]
            jz = torch.clamp(cam_tz[idx_v] - j_rot[:, 2], min=0.4)
            u_j = f_px * (jx / jz) + cx
            p_j = -f_px * (jy / jz) + cy

            pred_2d = torch.stack([u_j, p_j], dim=1)
            gt_2d = torch.tensor(ob["pts_2d"], dtype=torch.float32)
            vis_w = torch.tensor(ob["vis"], dtype=torch.float32).unsqueeze(1)
            # Normalized landmark reprojection loss (in ~100px units)
            loss_lm_total = loss_lm_total + ((vis_w * (pred_2d - gt_2d) / 100.0) ** 2).mean()

            # Silhouette scanline width & center loss across body height
            for sy, u_min_gt, u_max_gt in ob["scanlines"]:
                # Gaussian soft band in image Y around scanline sy
                w_band = torch.exp(-0.5 * ((p_v - sy) / 8.0) ** 2)
                log_w = torch.log(w_band + 1e-6)
                u_max_pred = (u_v * torch.softmax(u_v * 0.18 + log_w, dim=0)).sum()
                u_min_pred = (u_v * torch.softmax(-u_v * 0.18 + log_w, dim=0)).sum()
                w_pred = u_max_pred - u_min_pred
                w_gt = u_max_gt - u_min_gt
                c_pred = 0.5 * (u_max_pred + u_min_pred)
                c_gt = 0.5 * (u_max_gt + u_min_gt)
                loss_sil_total = loss_sil_total + (
                    ((w_pred - w_gt) / 40.0) ** 2 + 0.25 * ((c_pred - c_gt) / 40.0) ** 2
                ) / max(1, len(ob["scanlines"]))

        loss_lm_avg = loss_lm_total / n_views
        loss_sil_avg = loss_sil_total / n_views
        # Multi-view yaw drift regularization
        yaw_init_t = torch.tensor([o["yaw_init"] for o in valid_obs], dtype=torch.float32)
        loss_mv = 0.2 * ((yaw_params - yaw_init_t) ** 2).mean()

        total_loss = 12.0 * loss_height + 1.5 * loss_lm_avg + 3.5 * loss_sil_avg + loss_mv + loss_reg
        total_loss.backward()
        opt.step()

        if step in (0, 22, steps - 1):
            loss_history.append(
                {
                    "step": step,
                    "total_loss": round(float(total_loss.item()), 4),
                    "sil_loss": round(float(loss_sil_avg.item()), 4),
                    "lm_loss": round(float(loss_lm_avg.item()), 4),
                }
            )

    fit_s = time.perf_counter() - t0

    with torch.no_grad():
        verts_f, skel_f = mhr(identity_coeffs, pose_base, expr_base)
    v_cm_f = verts_f[0].cpu().numpy() * float(scale_param.item())
    s_cm_f = skel_f[0, :, :3].cpu().numpy() * float(scale_param.item())
    y_min_f = float(v_cm_f[:, 1].min())
    v_cm_f[:, 1] -= y_min_f
    s_cm_f[:, 1] -= y_min_f

    meas = compute_anthropometrics_cm(v_cm_f, s_cm_f)
    return {
        "fit_time_s": round(fit_s, 3),
        "views_used": [o["name"] for o in valid_obs],
        "identity_coeffs": identity_coeffs[0].detach().cpu().numpy().tolist(),
        "scale_factor": round(float(scale_param.item()), 4),
        "loss_history": loss_history,
        "measurements_cm": meas,
        "verts_m": v_cm_f / 100.0,
        "faces": mhr.character.mesh.faces,
    }


def compare_to_gt(pred: dict[str, float], gt: dict[str, float]) -> dict:
    rows = {}
    for k, gt_v in gt.items():
        pr_v = pred[k]
        abs_err = round(pr_v - gt_v, 2)
        rel_err = round(100.0 * abs(pr_v - gt_v) / max(1e-6, gt_v), 2)
        rows[k] = {
            "gt_cm": gt_v,
            "pred_cm": pr_v,
            "signed_error_cm": abs_err,
            "abs_error_cm": round(abs(abs_err), 2),
            "rel_error_pct": rel_err,
        }
    return rows


def main() -> None:
    gt_payload = json.loads((GT_DIR / "gt_measurements.json").read_text())
    gt_meas = gt_payload["ground_truth_measurements_cm"]
    intrinsics = gt_payload["camera_intrinsics"]
    target_h = float(gt_meas["height_cm"])
    mp_model_path = POC_DIR / "models/pose_landmarker_lite.task"

    mhr = MHR.from_files(device=torch.device("cpu"), lod=1)

    def load_img(name: str) -> np.ndarray:
        return cv2.imread(str(GT_DIR / "views" / f"{name}.png"))

    # 1. Primary 4-view Multi-View Fitting (Front + Side Left + Rear + Side Right)
    base_views = [
        {"name": "front", "img_bgr": load_img("front"), "yaw_init": 0.0},
        {"name": "side_left", "img_bgr": load_img("side_left"), "yaw_init": np.pi / 2.0},
        {"name": "rear", "img_bgr": load_img("rear"), "yaw_init": np.pi},
        {"name": "side_right", "img_bgr": load_img("side_right"), "yaw_init": 3.0 * np.pi / 2.0},
    ]
    obs_base = extract_view_observations(base_views, mp_model_path)
    res_base = fit_multiview_mhr(mhr, obs_base, target_h, intrinsics, steps=75)

    # Export primary fitted mesh
    fitted_mesh = trimesh.Trimesh(vertices=res_base["verts_m"], faces=res_base["faces"], process=False)
    fitted_mesh.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(
            name="AUREN_MHR_Fitted",
            baseColorFactor=[198, 148, 114, 255],
            roughnessFactor=0.62,
            metallicFactor=0.02,
        )
    )
    glb_out = OUT_DIR / "mhr_identity_fitted.glb"
    fitted_mesh.export(str(glb_out))

    # 2. Robustness Suite
    robustness = {}

    # A) Dim lighting (45% brightness)
    dim_views = [
        {**v, "img_bgr": np.clip(v["img_bgr"].astype(np.float32) * 0.45, 0, 255).astype(np.uint8)}
        for v in base_views
    ]
    obs_dim = extract_view_observations(dim_views, mp_model_path)
    res_dim = fit_multiview_mhr(mhr, obs_dim, target_h, intrinsics, steps=35)
    robustness["dim_lighting_45pct"] = {
        "valid_views": len([o for o in obs_dim if o.get("valid")]),
        "comparison": compare_to_gt(res_dim["measurements_cm"], gt_meas),
    }

    # B) Camera angle deviation (+8 deg yaw perturbation)
    dev_views = [
        {**v, "yaw_init": v["yaw_init"] + np.deg2rad(8.0 if i % 2 == 0 else -8.0)}
        for i, v in enumerate(base_views)
    ]
    obs_dev = extract_view_observations(dev_views, mp_model_path)
    res_dev = fit_multiview_mhr(mhr, obs_dev, target_h, intrinsics, steps=35)
    robustness["angle_deviation_8deg"] = {
        "valid_views": len([o for o in obs_dev if o.get("valid")]),
        "comparison": compare_to_gt(res_dev["measurements_cm"], gt_meas),
    }

    # C) Partial lower-body occlusion (bottom 22% masked out)
    occ_views = []
    for v in base_views:
        im = v["img_bgr"].copy()
        im[int(im.shape[0] * 0.78) :, :] = (242, 238, 231)
        occ_views.append({**v, "img_bgr": im})
    obs_occ = extract_view_observations(occ_views, mp_model_path)
    valid_occ = [o for o in obs_occ if o.get("valid")]
    if valid_occ:
        res_occ = fit_multiview_mhr(mhr, obs_occ, target_h, intrinsics, steps=35)
        robustness["partial_lower_occlusion"] = {
            "valid_views": len(valid_occ),
            "comparison": compare_to_gt(res_occ["measurements_cm"], gt_meas),
        }
    else:
        robustness["partial_lower_occlusion"] = {"valid_views": 0, "status": "REJECTED_BY_POSE_GATE"}

    # D) Clothed silhouette inflation (+15px mask dilation ~knitwear/outerwear)
    cloth_views = [{**v, "dilate_mask_px": 15} for v in base_views]
    obs_cloth = extract_view_observations(cloth_views, mp_model_path)
    res_cloth = fit_multiview_mhr(mhr, obs_cloth, target_h, intrinsics, steps=35)
    robustness["clothed_silhouette_dilation_15px"] = {
        "valid_views": len([o for o in obs_cloth if o.get("valid")]),
        "comparison": compare_to_gt(res_cloth["measurements_cm"], gt_meas),
    }

    # E) Incomplete views (Front-only ablation)
    obs_front = extract_view_observations([base_views[0]], mp_model_path)
    res_front = fit_multiview_mhr(mhr, obs_front, target_h, intrinsics, steps=35)
    robustness["front_only_incomplete_views"] = {
        "valid_views": len([o for o in obs_front if o.get("valid")]),
        "comparison": compare_to_gt(res_front["measurements_cm"], gt_meas),
    }

    gt_id = np.array(gt_payload["gt_identity_coeffs"], dtype=np.float32)
    fit_id = np.array(res_base["identity_coeffs"], dtype=np.float32)
    id_cosine = float(
        np.dot(gt_id, fit_id) / ((np.linalg.norm(gt_id) * np.linalg.norm(fit_id)) + 1e-8)
    )

    metrics = {
        "primary_multiview_fit": {
            "glb_path": str(glb_out),
            "glb_size_bytes": int(glb_out.stat().st_size),
            "fit_time_s": res_base["fit_time_s"],
            "views_used": res_base["views_used"],
            "scale_factor": res_base["scale_factor"],
            "identity_cosine_similarity": round(id_cosine, 4),
            "loss_history": res_base["loss_history"],
            "comparison": compare_to_gt(res_base["measurements_cm"], gt_meas),
        },
        "robustness_tests": robustness,
    }
    (OUT_DIR / "fitting_metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
