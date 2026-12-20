"""3D Virtual Try-On & Garment Visualisation tests (Milestone 18.2)."""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient


async def _register_and_login(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "first_name": "TryOn",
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


@pytest.mark.asyncio
async def test_tryon_body_model_camera_consent_provenance_and_revocation(
    client: AsyncClient,
) -> None:
    headers = await _register_and_login(
        client, f"tryon-cam-{uuid.uuid4().hex[:6]}@example.com"
    )

    # 1. Initially no consent and no measurements -> missing_fields explicitly listed, never invented
    bm0 = await client.get("/api/v1/intelligence/tryon/body-model", headers=headers)
    assert bm0.status_code == 200
    d0 = bm0.json()
    assert d0["measurement_storage_consent"] is False
    assert d0["camera_proportion_consent"] is False
    assert d0["completeness_pct"] == 0
    assert "chest_cm" in d0["missing_fields"]
    assert d0["proportions"]["chest_cm"] is None

    # 2. Camera estimate blocked without MEASUREMENT_STORAGE & CAMERA_PROPORTION_CAPTURE
    cam_blocked = await client.post(
        "/api/v1/intelligence/tryon/camera-estimate",
        headers=headers,
        json={"height_cm": 178.0, "chest_cm": 98.0, "confidence": 0.74},
    )
    assert cam_blocked.status_code == 403

    # 3. Grant MEASUREMENT_STORAGE only -> camera estimate still blocked without CAMERA_PROPORTION_CAPTURE
    c1 = await client.post(
        "/api/v1/account/consents",
        headers=headers,
        json={"consent_type": "MEASUREMENT_STORAGE", "granted": True},
    )
    assert c1.status_code == 200
    cam_still_blocked = await client.post(
        "/api/v1/intelligence/tryon/camera-estimate",
        headers=headers,
        json={"height_cm": 178.0, "chest_cm": 98.0, "confidence": 0.74},
    )
    assert cam_still_blocked.status_code == 403

    # 4. Grant CAMERA_PROPORTION_CAPTURE -> camera estimate saves as CAMERA_ESTIMATED, unvalidated
    c2 = await client.post(
        "/api/v1/account/consents",
        headers=headers,
        json={"consent_type": "CAMERA_PROPORTION_CAPTURE", "granted": True},
    )
    assert c2.status_code == 200
    cam_ok = await client.post(
        "/api/v1/intelligence/tryon/camera-estimate",
        headers=headers,
        json={"height_cm": 178.0, "chest_cm": 98.0, "shoulder_cm": 46.0, "confidence": 0.76},
    )
    assert cam_ok.status_code == 200, cam_ok.text
    d_cam = cam_ok.json()
    assert d_cam["provenance"]["source"] == "CAMERA_ESTIMATED"
    assert d_cam["provenance"]["is_validated"] is False
    assert d_cam["has_confirmed_measurements"] is False
    assert d_cam["proportions"]["chest_cm"] == 98.0
    assert "waist_cm" in d_cam["missing_fields"]
    assert d_cam["proportions"]["waist_cm"] is None

    # 5. Customer confirms measurements -> promoted to CUSTOMER_CONFIRMED & is_validated=True
    conf = await client.post(
        "/api/v1/intelligence/tryon/confirm-measurements",
        headers=headers,
        json={"waist_cm": 82.0},
    )
    assert conf.status_code == 200, conf.text
    d_conf = conf.json()
    assert d_conf["provenance"]["source"] == "CUSTOMER_CONFIRMED"
    assert d_conf["provenance"]["is_validated"] is True
    assert d_conf["has_confirmed_measurements"] is True
    assert d_conf["proportions"]["waist_cm"] == 82.0
    assert d_conf["proportions"]["chest_cm"] == 98.0

    # 6. Subsequent camera estimate without confirm_overwrite=True returns 409 Conflict
    cam_conflict = await client.post(
        "/api/v1/intelligence/tryon/camera-estimate",
        headers=headers,
        json={"height_cm": 180.0, "chest_cm": 100.0, "confirm_overwrite": False},
    )
    assert cam_conflict.status_code == 409

    # 7. Revoking MEASUREMENT_STORAGE hides decrypted proportions immediately
    rev = await client.post(
        "/api/v1/account/consents",
        headers=headers,
        json={"consent_type": "MEASUREMENT_STORAGE", "granted": False},
    )
    assert rev.status_code == 200
    bm_rev = await client.get("/api/v1/intelligence/tryon/body-model", headers=headers)
    assert bm_rev.status_code == 200
    assert bm_rev.json()["measurement_storage_consent"] is False
    assert bm_rev.json()["proportions"]["chest_cm"] is None


@pytest.mark.asyncio
async def test_tryon_session_fit_zones_availability_and_ownership(
    client: AsyncClient,
) -> None:
    headers_a = await _register_and_login(
        client, f"tryon-a-{uuid.uuid4().hex[:6]}@example.com"
    )
    headers_b = await _register_and_login(
        client, f"tryon-b-{uuid.uuid4().hex[:6]}@example.com"
    )

    # Grant consent & confirm measurements for Customer A
    await client.post(
        "/api/v1/account/consents",
        headers=headers_a,
        json={"consent_type": "MEASUREMENT_STORAGE", "granted": True},
    )
    await client.post(
        "/api/v1/intelligence/tryon/confirm-measurements",
        headers=headers_a,
        json={
            "height_cm": 179.0,
            "shoulder_cm": 46.0,
            "chest_cm": 98.0,
            "waist_cm": 82.0,
            "hip_cm": 98.0,
            "inseam_cm": 80.0,
        },
    )

    # Fetch catalogue products to find a purchasable clothing product, an enquiry-only product, and a rituals product
    prods_res = await client.get("/api/v1/products?page_size=100")
    assert prods_res.status_code == 200
    items = prods_res.json()["items"]
    purchasable_top = next(
        p
        for p in items
        if p.get("department_slug") == "clothing"
        and p.get("category_slug") in ("shirts", "knitwear", "outerwear", "t-shirts")
        and not p.get("is_coming_soon")
    )
    rituals_item = next(
        (p for p in items if p.get("department_slug") == "rituals"),
        None,
    )
    enquiry_item = next(
        (p for p in items if p.get("is_coming_soon")),
        None,
    )

    # 1. Purchasable top session -> 3D supported, suggested_size & fit_zones populated
    sess_res = await client.post(
        "/api/v1/intelligence/tryon/session",
        headers=headers_a,
        json={"product_slug": purchasable_top["slug"]},
    )
    assert sess_res.status_code == 200, sess_res.text
    sess = sess_res.json()
    assert sess["supports_3d"] is True
    assert sess["geometry_fidelity"] == "PROPORTIONAL_SHELL"
    assert sess["is_purchasable"] is True
    assert sess["is_enquiry_only"] is False
    assert sess["suggested_size"] is not None
    assert len(sess["fit_zones"]) >= 2
    assert len(sess["available_colors"]) >= 1

    # 2. Enquiry-only product -> must remain enquiry-only with no purchasable size recommendation
    if enquiry_item:
        enq_res = await client.post(
            "/api/v1/intelligence/tryon/session",
            headers=headers_a,
            json={"product_slug": enquiry_item["slug"]},
        )
        assert enq_res.status_code == 200
        enq = enq_res.json()
        assert enq["is_enquiry_only"] is True
        assert enq["is_purchasable"] is False
        assert enq["suggested_size"] is None

    # 3. Rituals product -> unsupported 3D with honest fallback
    if rituals_item:
        rit_res = await client.post(
            "/api/v1/intelligence/tryon/session",
            headers=headers_a,
            json={"product_slug": rituals_item["slug"]},
        )
        assert rit_res.status_code == 200
        rit = rit_res.json()
        assert rit["supports_3d"] is False
        assert rit["geometry_fidelity"] == "UNSUPPORTED_2D_ONLY"

    # 4. Save, list, ownership isolation, and delete
    save_res = await client.post(
        "/api/v1/intelligence/tryon/save",
        headers=headers_a,
        json={
            "product_id": purchasable_top["id"],
            "color_name": sess["selected_color"],
            "size": sess["selected_size"],
            "title": "Saved Studio Try-On",
        },
    )
    assert save_res.status_code == 201, save_res.text
    saved = save_res.json()
    viz_id = saved["id"]

    hist_a = await client.get("/api/v1/intelligence/tryon/history", headers=headers_a)
    assert hist_a.status_code == 200
    assert any(h["id"] == viz_id for h in hist_a.json())

    # Customer B cannot see or delete Customer A's visualisation
    hist_b = await client.get("/api/v1/intelligence/tryon/history", headers=headers_b)
    assert hist_b.status_code == 200
    assert all(h["id"] != viz_id for h in hist_b.json())

    del_b = await client.delete(f"/api/v1/intelligence/tryon/{viz_id}", headers=headers_b)
    assert del_b.status_code == 403

    # Customer A can delete
    del_a = await client.delete(f"/api/v1/intelligence/tryon/{viz_id}", headers=headers_a)
    assert del_a.status_code == 204
    hist_a2 = await client.get("/api/v1/intelligence/tryon/history", headers=headers_a)
    assert all(h["id"] != viz_id for h in hist_a2.json())


@pytest.mark.asyncio
async def test_guided_video_capture_lighting_guard_and_appearance_confirmation(
    client: AsyncClient,
) -> None:
    headers = await _register_and_login(
        client, f"digital-human-{uuid.uuid4().hex[:6]}@example.com"
    )

    # 1. Video capture blocked without consents
    no_consent = await client.post(
        "/api/v1/intelligence/tryon/video-capture",
        headers=headers,
        json={
            "height_cm": 179.0,
            "capture_mode": "GUIDED_VIDEO",
            "angles_captured": ["FRONT", "SIDE", "REAR", "TURNAROUND_360"],
            "lighting_score": 0.82,
            "framing_score": 0.85,
            "visibility_ok": True,
            "chest_cm": 99.0,
        },
    )
    assert no_consent.status_code == 403

    # Grant MEASUREMENT_STORAGE & CAMERA_PROPORTION_CAPTURE
    for ctype in ("MEASUREMENT_STORAGE", "CAMERA_PROPORTION_CAPTURE"):
        res = await client.post(
            "/api/v1/account/consents",
            headers=headers,
            json={"consent_type": ctype, "granted": True},
        )
        assert res.status_code == 200

    # 2. Low lighting / framing / visibility fails validation with 400
    bad_lighting = await client.post(
        "/api/v1/intelligence/tryon/video-capture",
        headers=headers,
        json={
            "height_cm": 179.0,
            "capture_mode": "GUIDED_VIDEO",
            "angles_captured": ["FRONT"],
            "lighting_score": 0.25,
            "framing_score": 0.85,
            "visibility_ok": True,
            "chest_cm": 99.0,
        },
    )
    assert bad_lighting.status_code == 400

    bad_visibility = await client.post(
        "/api/v1/intelligence/tryon/video-capture",
        headers=headers,
        json={
            "height_cm": 179.0,
            "capture_mode": "GUIDED_VIDEO",
            "angles_captured": ["FRONT"],
            "lighting_score": 0.82,
            "framing_score": 0.85,
            "visibility_ok": False,
            "chest_cm": 99.0,
        },
    )
    assert bad_visibility.status_code == 400

    # 3. Valid guided video capture saves unconfirmed camera estimate & complexion preview
    ok_video = await client.post(
        "/api/v1/intelligence/tryon/video-capture",
        headers=headers,
        json={
            "height_cm": 179.0,
            "capture_mode": "GUIDED_VIDEO",
            "angles_captured": ["FRONT", "SIDE", "REAR", "TURNAROUND_360"],
            "lighting_score": 0.84,
            "framing_score": 0.88,
            "visibility_ok": True,
            "shoulder_cm": 46.5,
            "chest_cm": 99.0,
            "waist_cm": 82.0,
            "hip_cm": 97.0,
            "inseam_cm": 80.5,
            "arm_length_cm": 63.0,
            "estimated_complexion_hex": "#c99774",
            "estimated_complexion_label": "Warm Medium",
            "confidence": 0.81,
        },
    )
    assert ok_video.status_code == 200, ok_video.text
    bm = ok_video.json()
    assert bm["provenance"]["source"] == "CAMERA_ESTIMATED"
    assert bm["provenance"]["is_validated"] is False
    assert bm["proportions"]["chest_cm"] == 99.0
    chest_detail = next(d for d in bm["measurement_details"] if d["field"] == "chest_cm")
    assert chest_detail["eligible_for_auto_sizing"] is False
    assert chest_detail["exclusion_reason"] is not None

    # 4. Customer confirms measurements, then video-capture overwrite guard returns 409 unless confirm_overwrite=True
    conf_res = await client.post(
        "/api/v1/intelligence/tryon/confirm-measurements",
        headers=headers,
        json={"chest_cm": 99.5, "height_cm": 179.0},
    )
    assert conf_res.status_code == 200
    assert conf_res.json()["provenance"]["is_validated"] is True

    overwrite_blocked = await client.post(
        "/api/v1/intelligence/tryon/video-capture",
        headers=headers,
        json={
            "height_cm": 180.0,
            "capture_mode": "PHOTO_FALLBACK",
            "angles_captured": ["FRONT", "SIDE"],
            "lighting_score": 0.8,
            "framing_score": 0.8,
            "visibility_ok": True,
            "chest_cm": 101.0,
            "confirm_overwrite": False,
        },
    )
    assert overwrite_blocked.status_code == 409

    # 5. Appearance starts unconfirmed (CAMERA_ESTIMATED) in session, then customer confirms
    products_res = await client.get("/api/v1/products?page_size=100")
    assert products_res.status_code == 200
    items = products_res.json().get("items", [])
    top = next(
        (
            p
            for p in items
            if p.get("department_slug") == "clothing"
            and p.get("category_slug") in {"shirts", "knitwear", "t-shirts", "outerwear"}
            and not p.get("is_coming_soon")
        ),
        None,
    )
    assert top is not None

    sess1 = await client.post(
        "/api/v1/intelligence/tryon/session",
        headers=headers,
        json={"product_slug": top["slug"]},
    )
    assert sess1.status_code == 200, sess1.text
    s1 = sess1.json()
    assert s1["appearance"]["source"] == "CAMERA_ESTIMATED"
    assert s1["appearance"]["is_confirmed"] is False
    assert s1["appearance"]["complexion_hex"] == "#c99774"

    # Customer reviews & confirms appearance manually
    app_res = await client.post(
        "/api/v1/intelligence/tryon/appearance",
        headers=headers,
        json={
            "complexion_hex": "#b8825e",
            "complexion_label": "Warm Tan",
            "hair_style": "SIDE_PART",
            "hair_hex": "#241d19",
            "confirm": True,
        },
    )
    assert app_res.status_code == 200, app_res.text
    app_data = app_res.json()
    assert app_data["source"] == "CUSTOMER_CONFIRMED"
    assert app_data["is_confirmed"] is True
    assert app_data["complexion_hex"] == "#b8825e"
    assert app_data["hair_style"] == "SIDE_PART"

    sess2 = await client.post(
        "/api/v1/intelligence/tryon/session",
        headers=headers,
        json={"product_slug": top["slug"]},
    )
    assert sess2.status_code == 200
    s2 = sess2.json()
    assert s2["appearance"]["source"] == "CUSTOMER_CONFIRMED"
    assert s2["appearance"]["is_confirmed"] is True
    assert s2["appearance"]["complexion_hex"] == "#b8825e"
    if top.get("primary_image_url"):
        assert s2["garment_texture_url"] is not None
