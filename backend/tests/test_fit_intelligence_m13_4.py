"""Milestone 13.4 tests: Fit Intelligence, AES-256-GCM profile integration, privacy & custom fit."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.commerce.database import AsyncSessionLocal
from app.commerce.intelligence.stylist import generate_stylist_recommendations
from app.commerce.models import (
    AgentExecutionTraceModel,
    Customer,
    Product,
    ProductPatternBinding,
)
from app.commerce.schemas.stylist import StylistRecommendIn
from app.core.security import create_access_token
from app.main import app


async def _create_customer(email: str) -> tuple[Customer, str]:
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        c = Customer(
            id=str(uuid.uuid4()),
            email=email,
            first_name="Fit",
            last_name="Tester",
            password_hash="not-for-login",
            role="CUSTOMER",
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        session.add(c)
        await session.commit()
        await session.refresh(c)
        return c, create_access_token(c.id, {"role": c.role})[0]


@pytest.mark.asyncio
async def test_fit_profile_status_and_consent_lifecycle():
    _, token = await _create_customer(f"fit-status-{uuid.uuid4()}@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # 1. Initially NO_PROFILE
        res = await client.get(
            "/api/v1/intelligence/fit/profile-status", headers=headers
        )
        assert res.status_code == 200
        body = res.json()
        assert body["has_active_profile"] is False
        assert body["status"] == "NO_PROFILE"

        # 2. Grant MEASUREMENT_STORAGE consent & create encrypted profile
        c_res = await client.post(
            "/api/v1/account/consents",
            headers=headers,
            json={
                "consent_type": "MEASUREMENT_STORAGE",
                "granted": True,
                "policy_version": "2026-12",
            },
        )
        assert c_res.status_code in (200, 201)

        m_res = await client.post(
            "/api/v1/account/measurements",
            headers=headers,
            json={
                "profile_label": "Primary",
                "measurements": {"chest_cm": 102.0, "waist_cm": 84.0},
            },
        )
        assert m_res.status_code in (200, 201)

        # 3. Now ACTIVE_CONSENTED
        res2 = await client.get(
            "/api/v1/intelligence/fit/profile-status", headers=headers
        )
        assert res2.status_code == 200
        assert res2.json()["has_active_profile"] is True
        assert res2.json()["status"] == "ACTIVE_CONSENTED"

        # 4. Revoke consent -> CONSENT_REQUIRED
        r_res = await client.post(
            "/api/v1/account/consents",
            headers=headers,
            json={
                "consent_type": "MEASUREMENT_STORAGE",
                "granted": False,
                "policy_version": "2026-12",
            },
        )
        assert r_res.status_code in (200, 201)

        res3 = await client.get(
            "/api/v1/intelligence/fit/profile-status", headers=headers
        )
        assert res3.status_code == 200
        assert res3.json()["measurement_storage_consent"] is False
        assert res3.json()["has_active_profile"] is False
        assert res3.json()["status"] in ("NO_PROFILE", "CONSENT_REQUIRED")


@pytest.mark.asyncio
async def test_fit_recommend_saved_profile_and_no_raw_measurement_leakage():
    customer, token = await _create_customer(f"fit-rec-{uuid.uuid4()}@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncSessionLocal() as session:
        prod = (
            await session.execute(
                select(Product)
                .where(Product.is_active == True, Product.approval_status == "APPROVED")
                .limit(1)
            )
        ).scalar_one()
        slug = prod.slug

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # Without profile -> INSUFFICIENT_DATA fallback
        r0 = await client.post(
            "/api/v1/intelligence/fit/recommend",
            headers=headers,
            json={"product_slug": slug, "fit_preference": "REGULAR"},
        )
        assert r0.status_code == 200
        assert r0.json()["fit_confidence"] == "INSUFFICIENT_DATA"
        assert r0.json()["measurement_profile_status"] == "NO_PROFILE"

        # Grant consent and save encrypted profile
        await client.post(
            "/api/v1/account/consents",
            headers=headers,
            json={
                "consent_type": "MEASUREMENT_STORAGE",
                "granted": True,
                "policy_version": "2026-12",
            },
        )
        await client.post(
            "/api/v1/account/measurements",
            headers=headers,
            json={
                "profile_label": "Tailored",
                "measurements": {
                    "chest_cm": 103.5,
                    "waist_cm": 85.5,
                    "shoulder_cm": 46.5,
                },
            },
        )

        r1 = await client.post(
            "/api/v1/intelligence/fit/recommend",
            headers=headers,
            json={
                "product_slug": slug,
                "fit_preference": "REGULAR",
                "use_saved_profile": True,
            },
        )
        assert r1.status_code == 200
        data = r1.json()
        assert data["measurement_profile_status"] == "ACTIVE_CONSENTED"
        assert data["trace_id"] is not None
        # Never expose raw measurement values in response
        raw_str = r1.text
        assert "103.5" not in raw_str
        assert "85.5" not in raw_str
        assert "46.5" not in raw_str

    # Verify AgentExecutionTraceModel also contains zero raw measurements
    async with AsyncSessionLocal() as session:
        trace = (
            await session.execute(
                select(AgentExecutionTraceModel).where(
                    AgentExecutionTraceModel.id == data["trace_id"]
                )
            )
        ).scalar_one()
        trace_blob = (trace.tool_calls_json or "") + (trace.error_message or "")
        assert "103.5" not in trace_blob
        assert "85.5" not in trace_blob
        assert "46.5" not in trace_blob
        assert "chest_cm" not in trace_blob


@pytest.mark.asyncio
async def test_custom_fit_eligibility_and_cross_customer_isolation():
    _, token_a = await _create_customer(f"fit-a-{uuid.uuid4()}@example.com")
    _, token_b = await _create_customer(f"fit-b-{uuid.uuid4()}@example.com")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    async with AsyncSessionLocal() as session:
        rtw_prod = (
            await session.execute(
                select(Product)
                .where(Product.is_active == True, Product.approval_status == "APPROVED")
                .limit(1)
            )
        ).scalar_one()
        binding = (
            await session.execute(
                select(ProductPatternBinding)
                .where(ProductPatternBinding.is_active == True)
                .limit(1)
            )
        ).scalar_one_or_none()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        elig_res = await client.get(
            f"/api/v1/intelligence/fit/products/{rtw_prod.id}/eligibility",
            headers=headers_a,
        )
        assert elig_res.status_code == 200
        assert "custom_fit_eligible" in elig_res.json()

        list_res = await client.get(
            "/api/v1/intelligence/fit/custom-configurations", headers=headers_a
        )
        assert list_res.status_code == 200
        assert isinstance(list_res.json(), list)

        # If a Form pattern binding exists in the catalog, test full create + isolation + delete
        if binding is not None:
            async with AsyncSessionLocal() as session:
                form_prod = (
                    await session.execute(
                        select(Product).where(Product.id == binding.product_id)
                    )
                ).scalar_one()
            elig_form = await client.get(
                f"/api/v1/intelligence/fit/products/{form_prod.id}/eligibility",
                headers=headers_a,
            )
            assert elig_form.status_code == 200
            opts = elig_form.json().get("form_options") or {}
            patterns = opts.get("base_patterns") or []
            fabrics = opts.get("fabrics") or []
            if patterns and fabrics:
                created = await client.post(
                    "/api/v1/intelligence/fit/custom-configurations",
                    headers=headers_a,
                    json={
                        "product_slug": form_prod.slug,
                        "base_pattern_id": patterns[0]["id"],
                        "fabric_id": fabrics[0]["id"],
                        "fit_preference": "REGULAR",
                        "confirm_configuration": True,
                    },
                )
                assert created.status_code == 201
                cfg_id = created.json()["id"]

                # Customer B cannot delete Customer A's configuration
                del_b = await client.delete(
                    f"/api/v1/intelligence/fit/custom-configurations/{cfg_id}",
                    headers=headers_b,
                )
                assert del_b.status_code in (403, 404)

                # Customer A can delete
                del_a = await client.delete(
                    f"/api/v1/intelligence/fit/custom-configurations/{cfg_id}",
                    headers=headers_a,
                )
                assert del_a.status_code == 204


@pytest.mark.asyncio
async def test_stylist_attaches_fit_guidance_safely():
    customer, token = await _create_customer(f"fit-stylist-{uuid.uuid4()}@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        await client.post(
            "/api/v1/account/consents",
            headers=headers,
            json={
                "consent_type": "MEASUREMENT_STORAGE",
                "granted": True,
                "policy_version": "2026-12",
            },
        )
        await client.post(
            "/api/v1/account/measurements",
            headers=headers,
            json={
                "profile_label": "Primary",
                "measurements": {"chest_cm": 100.0, "waist_cm": 82.0},
            },
        )

    async with AsyncSessionLocal() as session:
        res = await generate_stylist_recommendations(
            session,
            customer,
            StylistRecommendIn(prompt="Smart casual outfit for a gallery opening"),
        )
        assert len(res.outfits) >= 1
        for outfit in res.outfits:
            for rec in outfit.recommended_products:
                # Never expose raw measurements in fit_note
                if rec.fit_note:
                    assert "100.0" not in rec.fit_note
                    assert "82.0" not in rec.fit_note
