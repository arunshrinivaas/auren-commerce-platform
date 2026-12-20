"""Comprehensive tests for Fit & Size Guidance, deterministic recommendations, and privacy."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.commerce.models import Product, ProductReview, ProductVariant
from app.commerce.seed_catalogue_60 import seed_catalogue_60
from app.commerce.seed_catalogue_100 import seed_catalogue_100


async def _register_and_login(client: AsyncClient, email: str) -> str:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Fit", "last_name": "Tester"},
    )
    assert reg.status_code in (200, 201), reg.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert login.status_code == 200, login.text
    return login.json()["token"]["access_token"]


@pytest.mark.asyncio
async def test_fit_guides_across_clothing_footwear_and_form(
    client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        await seed_catalogue_60(session)
        await seed_catalogue_100(session)

    # 1. Clothing Shirt (APPROVED, ALPHA)
    shirt = await client.get("/api/v1/products/boxy-poplin-overshirt/fit-guide")
    assert shirt.status_code == 200
    sdata = shirt.json()
    assert sdata["sizing_system"] == "ALPHA"
    assert sdata["has_verified_garment_chart"] is False
    assert sdata["garment_chart"] == []
    assert len(sdata["body_chart"]) >= 4

    # 2. Footwear (COMING_SOON, UK_FOOTWEAR)
    shoe = await client.get("/api/v1/products/penny-loafer/fit-guide")
    assert shoe.status_code == 200
    assert shoe.json()["sizing_system"] == "UK_FOOTWEAR"
    assert shoe.json()["required_measurements"] == ["foot_length_cm"]

    # 3. Form Underwear differentiation (woven boxer vs undershirt)
    woven = await client.get("/api/v1/products/classic-woven-boxer/fit-guide")
    undershirt = await client.get("/api/v1/products/premium-cotton-undershirt/fit-guide")
    assert woven.status_code == 200 and undershirt.status_code == 200
    assert woven.json()["sizing_system"] == "UNDERWEAR_WAIST"
    assert woven.json()["fit_classification"] == "RELAXED"
    assert undershirt.json()["sizing_system"] == "ALPHA"
    assert undershirt.json()["fit_classification"] == "SLIM"


@pytest.mark.asyncio
async def test_fit_recommendation_determinism_stock_privacy_and_reviews(
    client: AsyncClient,
    test_session_factory,
) -> None:
    async with test_session_factory() as session:
        await seed_catalogue_60(session)
        await seed_catalogue_100(session)

    # Missing measurement -> INSUFFICIENT_DATA (never defaults to M/L)
    miss = await client.post(
        "/api/v1/products/boxy-poplin-overshirt/fit-recommendation",
        json={},
    )
    assert miss.status_code == 200
    assert miss.json()["recommended_size"] is None
    assert miss.json()["confidence"] == "INSUFFICIENT_DATA"
    assert "chest_cm" in miss.json()["missing_measurements"]

    # Valid primary + secondary -> HIGH confidence
    rec_high = await client.post(
        "/api/v1/products/boxy-poplin-overshirt/fit-recommendation",
        json={"chest_cm": 98.0, "shoulder_cm": 46.0},
    )
    assert rec_high.status_code == 200
    assert rec_high.json()["recommended_size"] == "M"
    assert rec_high.json()["confidence"] == "HIGH"

    # Footwear recommendation
    shoe_rec = await client.post(
        "/api/v1/products/penny-loafer/fit-recommendation",
        json={"foot_length_cm": 27.1},
    )
    assert shoe_rec.status_code == 200
    assert shoe_rec.json()["recommended_size"] == "UK 9"

    # Invalid measurement rejected (422)
    bad = await client.post(
        "/api/v1/products/penny-loafer/fit-recommendation",
        json={"foot_length_cm": 5.0},
    )
    assert bad.status_code == 422

    # Out-of-stock ideal size must NEVER be recommended
    async with test_session_factory() as session:
        prod = await session.scalar(select(Product).where(Product.slug == "boxy-poplin-overshirt"))
        assert prod is not None
        m_variants = (
            await session.scalars(
                select(ProductVariant).where(
                    ProductVariant.product_id == prod.id, ProductVariant.size == "M"
                )
            )
        ).all()
        for mv in m_variants:
            mv.stock_quantity = 0
        await session.commit()

    oos_rec = await client.post(
        "/api/v1/products/boxy-poplin-overshirt/fit-recommendation",
        json={"chest_cm": 98.0},
    )
    assert oos_rec.status_code == 200
    assert oos_rec.json()["recommended_size"] is None
    assert oos_rec.json()["unavailable_ideal_size"] == "M"
    assert oos_rec.json()["alternative_size"] in ("S", "L")

    # Saved encrypted measurement profile requires auth + consent
    unauth = await client.post(
        "/api/v1/products/stand-collar-twill-shirt/fit-recommendation",
        json={"use_saved_profile": True},
    )
    assert unauth.status_code == 403

    token = await _register_and_login(client, "fituser@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    no_consent = await client.post(
        "/api/v1/products/stand-collar-twill-shirt/fit-recommendation",
        json={"use_saved_profile": True},
        headers=headers,
    )
    assert no_consent.status_code == 403

    # Grant consent & save encrypted measurement profile
    await client.post(
        "/api/v1/account/consents",
        json={"consent_type": "MEASUREMENT_STORAGE", "granted": True, "policy_version": "2026-01"},
        headers=headers,
    )
    prof = await client.post(
        "/api/v1/account/measurements",
        json={"profile_label": "Primary", "measurements": {"chest_cm": 104.0, "shoulder_cm": 48.0}},
        headers=headers,
    )
    assert prof.status_code == 201

    saved_rec = await client.post(
        "/api/v1/products/stand-collar-twill-shirt/fit-recommendation",
        json={"use_saved_profile": True},
        headers=headers,
    )
    assert saved_rec.status_code == 200
    assert saved_rec.json()["used_saved_profile"] is True
    assert saved_rec.json()["recommended_size"] == "L"
    assert saved_rec.json()["confidence"] == "HIGH"

    # Revoke consent -> must fail closed (403)
    await client.post(
        "/api/v1/account/consents",
        json={"consent_type": "MEASUREMENT_STORAGE", "granted": False, "policy_version": "2026-01"},
        headers=headers,
    )
    revoked_rec = await client.post(
        "/api/v1/products/stand-collar-twill-shirt/fit-recommendation",
        json={"use_saved_profile": True},
        headers=headers,
    )
    assert revoked_rec.status_code == 403
