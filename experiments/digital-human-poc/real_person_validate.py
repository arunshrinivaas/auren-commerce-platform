"""Consented Real-Person Multi-View Validation Workflow (Milestone 3)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import ConvexHull
import torch
import trimesh

POC_DIR = Path(__file__).resolve().parent
if str(POC_DIR) not in sys.path:
    sys.path.insert(0, str(POC_DIR))

from multiview_identity_fitter import (  # noqa: E402
    MHR,
    extract_view_observations,
    fit_multiview_mhr,
)

HIGH_RISK_MANUAL_TAPE_REQUIRED = {
    "shoulder_width_cm",
    "chest_circumference_cm",
    "waist_circumference_cm",
    "neck_circumference_cm",
    "thigh_circumference_cm",
}


def slice_circ(verts_cm: np.ndarray, y_target: float, band: float = 1.6, max_abs_x: float = 18.0) -> float:
    mask = (np.abs(verts_cm[:, 1] - y_target) <= band) & (np.abs(verts_cm[:, 0]) <= max_abs_x)
    pts = verts_cm[mask][:, [0, 2]]
    if len(pts) < 8:
        return 0.0
    return float(ConvexHull(pts).area)


def extract_extended_measurements_cm(verts_m: np.ndarray, base_meas: dict[str, float]) -> dict[str, float]:
    vc = verts_m * 100.0
    h = float(vc[:, 1].max() - vc[:, 1].min())
    # Neck (~86% H) and single-leg thigh (~39% H, x > 2cm)
    neck_c = slice_circ(vc, 0.86 * h, band=1.2, max_abs_x=9.0)
    thigh_mask = (np.abs(vc[:, 1] - 0.39 * h) <= 1.8) & (vc[:, 0] > 2.0) & (vc[:, 0] < 22.0)
    pts_th = vc[thigh_mask][:, [0, 2]]
    thigh_c = float(ConvexHull(pts_th).area) if len(pts_th) >= 8 else 0.0
    return {
        **base_meas,
        "neck_circumference_cm": round(neck_c, 2),
        "thigh_circumference_cm": round(thigh_c, 2),
    }


def run_volunteer_validation(manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text())
    if not manifest.get("consent_signed"):
        raise PermissionError("Explicit volunteer consent (consent_signed=true) is required.")

    tape = manifest.get("tape_measurements_cm", {})
    missing_tape = [k for k, v in tape.items() if v is None]
    media = manifest.get("media", {})
    view_keys = [("front", "front_image", 0.0), ("side_left", "left_image", np.pi / 2), ("rear", "rear_image", np.pi), ("side_right", "right_image", 3 * np.pi / 2)]
    missing_media = [k for _, k, _ in view_keys if not media.get(k) or not Path(media[k]).exists()]

    if missing_tape or missing_media:
        return {
            "status": "PENDING_VOLUNTEER_CAPTURE",
            "volunteer_id": manifest.get("volunteer_id"),
            "missing_tape_measurements": missing_tape,
            "missing_media_files": missing_media,
            "note": "No real-person capture fabricated. Provide consented video/views and tape measurements to execute.",
        }

    views = []
    for vname, mkey, yaw in view_keys:
        img = cv2.imread(str(media[mkey]))
        if img is None:
            raise FileNotFoundError(f"Unable to read {media[mkey]}")
        views.append({"name": vname, "img_bgr": img, "yaw_init": yaw})

    mp_model = POC_DIR / "models/pose_landmarker_lite.task"
    obs = extract_view_observations(views, mp_model)
    mhr = MHR.from_files(device=torch.device("cpu"), lod=1)
    h0, w0 = views[0]["img_bgr"].shape[:2]
    intrinsics = {"width": w0, "height": h0, "focal_px": float(max(h0, w0) * 1.25), "cam_dist_m": 3.0, "cam_y_m": 0.9}

    fit_res = fit_multiview_mhr(mhr, obs, float(manifest["height_cm"]), intrinsics, steps=75)
    pred = extract_extended_measurements_cm(fit_res["verts_m"], fit_res["measurements_cm"])

    comparison = {}
    for k, gt_v in tape.items():
        pr_v = pred.get(k)
        abs_e = round(abs(pr_v - gt_v), 2)
        rel_e = round(100.0 * abs_e / max(1e-6, gt_v), 2)
        conf = "HIGH" if (k not in HIGH_RISK_MANUAL_TAPE_REQUIRED and rel_e <= 4.0) else "LOW"
        comparison[k] = {
            "ground_truth_cm": gt_v,
            "reconstructed_cm": pr_v,
            "abs_error_cm": abs_e,
            "rel_error_pct": rel_e,
            "confidence": conf,
            "manual_tape_required": k in HIGH_RISK_MANUAL_TAPE_REQUIRED or conf == "LOW",
        }

    return {
        "status": "VALIDATED",
        "volunteer_id": manifest.get("volunteer_id"),
        "face_identity_stored": bool(manifest.get("face_identity_consent")),
        "comparison": comparison,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python real_person_validate.py <volunteer_manifest.json>")
        sys.exit(0)
    # Note: multiview_identity_fitter chdirs into mhr_repo on import, so check POC_DIR fallback
    arg_p = Path(sys.argv[1])
    if not arg_p.exists():
        arg_p = POC_DIR / arg_p.name
    out = run_volunteer_validation(arg_p)
    print(json.dumps(out, indent=2))
