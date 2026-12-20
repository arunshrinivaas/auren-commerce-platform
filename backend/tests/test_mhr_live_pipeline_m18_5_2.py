"""Live MediaPipe + Meta MHR multi-view reconstruction pipeline tests (Milestone 18.5.2)."""

from __future__ import annotations

import base64
import json
import uuid
from pathlib import Path

import pytest
from httpx import AsyncClient

REPO_ROOT = Path(__file__).resolve().parents[2]
GT_DIR = REPO_ROOT / "experiments/digital-human-poc/output/gt_dataset"


async def _register_and_login(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "first_name": "LiveMHR",
            "last_name": "Tester",
        },
    )
    assert reg.status_code in (200, 201), reg.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['token']['access_token']}"}


def _b64_png(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


@pytest.mark.asyncio
async def test_live_mediapipe_mhr_reconstruction_gt_provenance_and_fit_gating(
    client: AsyncClient,
) -> None:
    headers_a = await _register_and_login(client, f"mhr-live-a-{uuid.uuid4().hex[:6]}@example.com")
    headers_b = await _register_and_login(client, f"mhr-live-b-{uuid.uuid4().hex[:6]}@example.com")

    gt_meta = json.loads((GT_DIR / "gt_measurements.json").read_text())
    target_h = float(gt_meta["ground_truth_measurements_cm"]["height_cm"])

    frames = [
        {"angle": "FRONT", "image_b64": _b64_png(GT_DIR / "views/front.png")},
        {"angle": "LEFT_SIDE", "image_b64": _b64_png(GT_DIR / "views/side_left.png")},
        {"angle": "REAR", "image_b64": _b64_png(GT_DIR / "views/rear.png")},
        {"angle": "RIGHT_SIDE", "image_b64": _b64_png(GT_DIR / "views/side_right.png")},
    ]

    # 1. Blocked without consents (403)
    res_no_consent = await client.post(
        "/api/v1/intelligence/tryon/reconstruct-from-video",
        headers=headers_a,
        json={"height_cm": target_h, "frames": frames},
    )
    assert res_no_consent.status_code == 403

    for ctype in ("MEASUREMENT_STORAGE", "CAMERA_PROPORTION_CAPTURE"):
        c_res = await client.post(
            "/api/v1/account/consents",
            headers=headers_a,
            json={"consent_type": ctype, "granted": True},
        )
        assert c_res.status_code == 200

    # 2. Invalid/blank frame fails cleanly with 422 (no fabricated fallback)
    blank_b64 = "data:image/png;base64," + base64.b64encode(b"not-an-image-payload-0000000000").decode("ascii")
    res_bad = await client.post(
        "/api/v1/intelligence/tryon/reconstruct-from-video",
        headers=headers_a,
        json={"height_cm": target_h, "frames": [{"angle": "FRONT", "image_b64": blank_b64}]},
    )
    assert res_bad.status_code == 422

    # 3. Live multi-view MediaPipe + Meta MHR reconstruction on synthetic GT dataset
    res_ok = await client.post(
        "/api/v1/intelligence/tryon/reconstruct-from-video",
        headers=headers_a,
        json={"height_cm": target_h, "frames": frames},
    )
    assert res_ok.status_code == 200, res_ok.text
    bm = res_ok.json()
    assert bm["provenance"]["source"] == "CAMERA_ESTIMATED"
    assert bm["provenance"]["is_validated"] is False
    assert bm["reconstructed_glb_url"] is not None
    assert bm["reconstruction_quality"]["vertices"] == 18439
    assert len(bm["reconstruction_quality"]["valid_views"]) == 4
    assert abs(bm["proportions"]["height_cm"] - target_h) < 1.5

    # All unvalidated measurements must be excluded from auto-sizing
    assert all(d["eligible_for_auto_sizing"] is False for d in bm["measurement_details"])

    # 4. Serve GLB with ownership isolation
    glb_a = await client.get("/api/v1/intelligence/tryon/model.glb", headers=headers_a)
    assert glb_a.status_code == 200
    assert glb_a.content[:4] == b"glTF"

    glb_b = await client.get("/api/v1/intelligence/tryon/model.glb", headers=headers_b)
    assert glb_b.status_code == 404

    # 5. Approve reconstruction: preserves CAMERA_ESTIMATED provenance!
    app_res = await client.post(
        "/api/v1/intelligence/tryon/approve-reconstruction",
        headers=headers_a,
    )
    assert app_res.status_code == 200, app_res.text
    bm_app = app_res.json()
    assert bm_app["provenance"]["source"] == "CAMERA_ESTIMATED"
    assert bm_app["provenance"]["is_validated"] is True

    by_field = {d["field"]: d for d in bm_app["measurement_details"]}
    assert by_field["height_cm"]["eligible_for_auto_sizing"] is True
    assert by_field["inseam_cm"]["eligible_for_auto_sizing"] is True
    assert by_field["chest_cm"]["eligible_for_auto_sizing"] is False
    assert by_field["chest_cm"]["exclusion_reason"] is not None

    # 6. PDP Fit Intelligence must exclude low-confidence camera chest_cm
    fit_res = await client.post(
        "/api/v1/products/stand-collar-twill-shirt/fit-recommendation",
        headers=headers_a,
        json={"use_saved_profile": True},
    )
    assert fit_res.status_code == 200, fit_res.text
    fit_data = fit_res.json()
    assert fit_data["confidence"] == "INSUFFICIENT_DATA"
    assert "chest_cm" in fit_data["missing_measurements"]

    # 7. Size-specific Stand Collar Twill Shirt garment GLB + session URL + ownership
    sess_res = await client.post(
        "/api/v1/intelligence/tryon/session",
        headers=headers_a,
        json={"product_slug": "stand-collar-twill-shirt", "size": "M", "color_name": "Stone"},
    )
    assert sess_res.status_code == 200
    assert sess_res.json()["garment_glb_url"] is not None

    g_s = await client.get(
        "/api/v1/intelligence/tryon/garment.glb?product_slug=stand-collar-twill-shirt&size=S&color=Stone",
        headers=headers_a,
    )
    g_xl = await client.get(
        "/api/v1/intelligence/tryon/garment.glb?product_slug=stand-collar-twill-shirt&size=XL&color=Stone",
        headers=headers_a,
    )
    assert g_s.status_code == 200 and g_s.content[:4] == b"glTF"
    assert g_xl.status_code == 200 and g_xl.content[:4] == b"glTF"
    assert g_s.content != g_xl.content

    g_b = await client.get(
        "/api/v1/intelligence/tryon/garment.glb?product_slug=stand-collar-twill-shirt&size=M&color=Stone",
        headers=headers_b,
    )
    assert g_b.status_code == 404
