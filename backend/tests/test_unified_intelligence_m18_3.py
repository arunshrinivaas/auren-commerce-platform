"""Unified Customer Intelligence & Specialist Agent Integration tests (Milestone 18.3)."""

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
            "first_name": "Unified",
            "last_name": "Intel",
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
async def test_unified_context_cache_consent_isolation_and_feedback(
    client: AsyncClient,
) -> None:
    headers_a = await _register_and_login(
        client, f"u183a-{uuid.uuid4().hex[:6]}@example.com"
    )
    headers_b = await _register_and_login(
        client, f"u183b-{uuid.uuid4().hex[:6]}@example.com"
    )

    # 1. Grant personalisation consent & set explicit profile preferences for Customer A
    c_pers = await client.post(
        "/api/v1/personalisation/consent",
        headers=headers_a,
        json={"personalisation_consent": True, "behavioural_consent": True},
    )
    assert c_pers.status_code == 200

    upd = await client.put(
        "/api/v1/personalisation/preferences",
        headers=headers_a,
        json={
            "preferred_styles": ["Architectural"],
            "excluded_colors": ["Oxblood"],
            "budget_max_paise": 1200000,
        },
    )
    assert upd.status_code == 200

    # 2. Add a wardrobe item for Customer A
    w_res = await client.post(
        "/api/v1/intelligence/wardrobe/items",
        headers=headers_a,
        json={
            "name": "Charcoal Merino Crewneck",
            "category": "Shirts",
            "garment_type": "Shirt",
            "dominant_colors": ["Charcoal"],
        },
    )
    assert w_res.status_code == 201, w_res.text

    # 3. Context assembly -> cache miss first, cache hit second
    ctx1 = await client.get("/api/v1/intelligence/unified/context", headers=headers_a)
    assert ctx1.status_code == 200
    d1 = ctx1.json()
    assert d1["cache_hit"] is False
    assert d1["consents"]["personalisation"] is True
    assert d1["confirmed_profile"]["excluded_colors"] == ["Oxblood"]
    assert d1["wardrobe"]["total_items"] == 1

    ctx2 = await client.get("/api/v1/intelligence/unified/context", headers=headers_a)
    assert ctx2.status_code == 200
    assert ctx2.json()["cache_hit"] is True

    # 4. Ownership isolation: Customer B sees 0 wardrobe items and no Customer A profile
    ctx_b = await client.get("/api/v1/intelligence/unified/context", headers=headers_b)
    assert ctx_b.status_code == 200
    assert ctx_b.json()["wardrobe"]["total_items"] == 0
    assert ctx_b.json()["confirmed_profile"]["excluded_colors"] == []

    # 5. Feedback loop updates derived signals without overwriting explicit confirmed_profile
    fb = await client.post(
        "/api/v1/intelligence/unified/feedback",
        headers=headers_a,
        json={
            "feedback_type": "USEFUL",
            "category_slug": "shirts",
            "note": "Great architectural silhouette",
        },
    )
    assert fb.status_code == 200, fb.text
    fb_data = fb.json()
    assert fb_data["recorded"] is True
    assert fb_data["cache_invalidated"] is True
    assert fb_data["context"]["feedback"]["useful_count"] == 1
    assert fb_data["context"]["confirmed_profile"]["excluded_colors"] == ["Oxblood"]
    assert len(fb_data["context"]["derived_signals"]) >= 1
    assert all(s["confirmed"] is False for s in fb_data["context"]["derived_signals"])

    # 6. Consent revocation clears derived signals & invalidates cache automatically
    rev = await client.post(
        "/api/v1/personalisation/consent",
        headers=headers_a,
        json={"personalisation_consent": False, "behavioural_consent": False},
    )
    assert rev.status_code == 200
    ctx_rev = await client.get("/api/v1/intelligence/unified/context", headers=headers_a)
    assert ctx_rev.status_code == 200
    d_rev = ctx_rev.json()
    assert d_rev["cache_hit"] is False
    assert d_rev["consents"]["personalisation"] is False
    assert d_rev["derived_signals"] == []
    assert d_rev["wishlist_product_ids"] == []


@pytest.mark.asyncio
async def test_occasion_outfit_optimisation_stylist_and_registry(
    client: AsyncClient,
) -> None:
    headers = await _register_and_login(
        client, f"u183occ-{uuid.uuid4().hex[:6]}@example.com"
    )

    # Add owned wardrobe shirt so occasion engine uses it without duplicate purchase
    await client.post(
        "/api/v1/intelligence/wardrobe/items",
        headers=headers,
        json={
            "name": "Owned Crisp White Poplin Shirt",
            "category": "Shirts",
            "garment_type": "Shirt",
            "dominant_colors": ["White"],
        },
    )

    # Set budget cap and excluded colour
    await client.put(
        "/api/v1/personalisation/preferences",
        headers=headers,
        json={
            "excluded_colors": ["Oxblood"],
            "budget_max_paise": 2000000,
        },
    )

    # 1. Occasion outfit generation (with deterministic fallback when LLM disabled)
    occ = await client.post(
        "/api/v1/intelligence/unified/occasion-outfit",
        headers=headers,
        json={
            "occasion": "Business Presentation",
            "prefer_owned_wardrobe": True,
            "use_llm_enhancement": False,
        },
    )
    assert occ.status_code == 200, occ.text
    d_occ = occ.json()
    assert d_occ["execution_mode"] == "DETERMINISTIC_FALLBACK"
    assert d_occ["wardrobe_items_used"] >= 1
    assert d_occ["within_budget"] is True
    assert any(
        s["source"] == "WARDROBE" and s["already_owned"] is True
        for s in d_occ["slots"]
    )
    assert all(
        (s["color"] or "").lower() != "oxblood" for s in d_occ["slots"]
    )

    # 2. Personal Stylist ADK specialist consumes customer context
    st_res = await client.post(
        "/api/v1/intelligence/stylist/recommend",
        headers=headers,
        json={"prompt": "Outfit for a formal business meeting"},
    )
    assert st_res.status_code == 200, st_res.text

    # 3. Capabilities registry includes unified_customer_intelligence and occasion_intelligence
    caps_res = await client.get("/api/v1/intelligence/capabilities")
    assert caps_res.status_code == 200
    cap_names = {c["agent_name"] for c in caps_res.json()}
    assert "unified_customer_intelligence" in cap_names
    assert "occasion_intelligence" in cap_names
