"""Profile & Customer Intelligence Foundation tests (Milestone 18.1)."""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient


async def _login_buyer(client: AsyncClient, email: str) -> dict[str, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "first_name": "Profile",
            "last_name": "Owner",
        },
    )
    assert reg.status_code in (200, 201), reg.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['token']['access_token']}"}


@pytest.mark.asyncio
async def test_unified_profile_provenance_consent_and_measurement_guards(
    client: AsyncClient,
) -> None:
    headers_a = await _login_buyer(client, f"p18a-{uuid.uuid4().hex[:6]}@example.com")
    headers_b = await _login_buyer(client, f"p18b-{uuid.uuid4().hex[:6]}@example.com")

    # 1. Update 6-category profile attributes
    upd = await client.put(
        "/api/v1/personalisation/preferences",
        headers=headers_a,
        json={
            "preferred_units": "in",
            "preferred_styles": ["Architectural"],
            "preferred_fits": ["Boxy"],
            "preferred_colors": ["Warm White"],
            "excluded_colors": ["Oxblood"],
            "preferred_materials": ["Cotton Poplin"],
            "preferred_occasions": ["Work", "Travel"],
            "appearance_preferences": {"complexion": "Warm Olive", "contrast": "Tonal"},
            "preferred_sizes": {"shirts": "L", "trousers": "32"},
            "budget_min_paise": 200000,
            "budget_max_paise": 2000000,
        },
    )
    assert upd.status_code == 200, upd.text
    prof = upd.json()
    assert prof["preferred_units"] == "in"
    assert prof["excluded_colors"] == ["Oxblood"]
    assert prof["preferred_materials"] == ["Cotton Poplin"]
    assert prof["preferred_sizes"] == {"shirts": "L", "trousers": "32"}
    assert prof["completeness_percent"] > 80
    assert prof["attribute_provenance"]["preferred_materials"]["source"] == "CUSTOMER_CONFIRMED"

    # 2. Grant PERSONALISATION consent -> recommendations use explicit signals
    c_on = await client.post(
        "/api/v1/personalisation/consent",
        headers=headers_a,
        json={"personalisation_consent": True},
    )
    assert c_on.status_code == 200
    rec_on = await client.get("/api/v1/personalisation/recommendations", headers=headers_a)
    assert rec_on.status_code == 200
    assert rec_on.json()["is_personalised"] is True

    # 3. Revoke PERSONALISATION consent -> stops explicit personalised boosting
    c_off = await client.post(
        "/api/v1/personalisation/consent",
        headers=headers_a,
        json={"personalisation_consent": False},
    )
    assert c_off.status_code == 200
    rec_off = await client.get("/api/v1/personalisation/recommendations", headers=headers_a)
    assert rec_off.status_code == 200
    assert rec_off.json()["is_personalised"] is False

    # 4. Measurement provenance & CAMERA_PROPORTION_CAPTURE consent enforcement
    assert (
        await client.post(
            "/api/v1/account/consents",
            headers=headers_a,
            json={"consent_type": "MEASUREMENT_STORAGE", "granted": True},
        )
    ).status_code == 200

    # Camera-estimated measurement without CAMERA_PROPORTION_CAPTURE consent -> 403
    cam_no_consent = await client.post(
        "/api/v1/account/measurements",
        headers=headers_a,
        json={
            "profile_label": "Camera Draft",
            "measurements": {"height_cm": 178.0, "chest_cm": 98.0},
            "source": "CAMERA_ESTIMATED",
            "confidence": 0.72,
        },
    )
    assert cam_no_consent.status_code == 403

    # Create CUSTOMER_CONFIRMED measurement profile
    confirmed = await client.post(
        "/api/v1/account/measurements",
        headers=headers_a,
        json={
            "profile_label": "Confirmed Body",
            "measurements": {"height_cm": 178.0, "chest_cm": 98.0, "waist_cm": 82.0},
            "source": "CUSTOMER_CONFIRMED",
        },
    )
    assert confirmed.status_code == 201, confirmed.text
    meas_id = confirmed.json()["id"]
    assert confirmed.json()["is_validated"] is True
    assert confirmed.json()["source"] == "CUSTOMER_CONFIRMED"

    # Grant CAMERA_PROPORTION_CAPTURE consent, then verify overwrite guard (409)
    assert (
        await client.post(
            "/api/v1/account/consents",
            headers=headers_a,
            json={"consent_type": "CAMERA_PROPORTION_CAPTURE", "granted": True},
        )
    ).status_code == 200
    overwrite_blocked = await client.put(
        f"/api/v1/account/measurements/{meas_id}",
        headers=headers_a,
        json={
            "measurements": {"height_cm": 180.0, "chest_cm": 100.0},
            "source": "CAMERA_ESTIMATED",
            "confidence": 0.78,
        },
    )
    assert overwrite_blocked.status_code == 409

    # Customer B cannot access or delete Customer A's measurement profile (404)
    assert (
        await client.delete(f"/api/v1/account/measurements/{meas_id}", headers=headers_b)
    ).status_code == 404

    # 5. Reset personalisation clears all 6 new fields
    rst = await client.post("/api/v1/personalisation/reset", headers=headers_a)
    assert rst.status_code == 200
    assert rst.json()["excluded_colors"] == []
    assert rst.json()["preferred_materials"] == []
    assert rst.json()["preferred_sizes"] == {}
