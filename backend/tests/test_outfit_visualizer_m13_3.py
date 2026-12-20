"""Milestone 13.3 tests: AI Outfit Visualizer composition, mocked generation, fallback, idempotency & privacy."""

from __future__ import annotations

import struct
import uuid
import zlib
from datetime import datetime, timezone
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.commerce.database import AsyncSessionLocal
from app.commerce.intelligence.image_gen import (
    ImageGenerationResult,
    ImageProviderQuotaError,
    ImageProviderTimeoutError,
)
from app.commerce.intelligence.stylist import generate_stylist_recommendations
from app.commerce.intelligence.visualizer import generate_outfit_visualization
from app.commerce.models import Customer, Product
from app.commerce.schemas.stylist import StylistRecommendIn
from app.commerce.schemas.visualizer import VisualizerGenerateIn
from app.commerce.schemas.wardrobe import WardrobeManualCreateIn
from app.commerce.services.wardrobe_service import create_manual_wardrobe_item
from app.core.security import create_access_token
from app.main import app


def _make_png_bytes(width: int = 128, height: int = 128) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    row = b"\x00" + b"\x25\x25\x22" * width
    idat = zlib.compress(row * height)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


async def _create_customer(email: str) -> tuple[Customer, str]:
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        c = Customer(
            id=str(uuid.uuid4()),
            email=email,
            first_name="Viz",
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


class _MockSuccessProvider:
    def __init__(self) -> None:
        self.calls = 0

    async def generate_image(self, *, prompt: str, timeout_seconds: float = 12.0) -> ImageGenerationResult:
        _ = (prompt, timeout_seconds)
        self.calls += 1
        return ImageGenerationResult(
            image_bytes=_make_png_bytes(),
            mime_type="image/png",
            provider_name="mock_imagen",
            model_name="mock-v1",
        )


class _MockTimeoutProvider:
    async def generate_image(self, *, prompt: str, timeout_seconds: float = 12.0) -> ImageGenerationResult:
        _ = (prompt, timeout_seconds)
        raise ImageProviderTimeoutError("Timed out")


class _MockQuotaProvider:
    async def generate_image(self, *, prompt: str, timeout_seconds: float = 12.0) -> ImageGenerationResult:
        _ = (prompt, timeout_seconds)
        raise ImageProviderQuotaError("429 RESOURCE_EXHAUSTED")


@pytest.mark.asyncio
async def test_visualizer_mocked_success_idempotency_fallback_and_privacy() -> None:
    c1, tok1 = await _create_customer(f"viz1-{uuid.uuid4()}@example.com")
    c2, tok2 = await _create_customer(f"viz2-{uuid.uuid4()}@example.com")
    h1 = {"Authorization": f"Bearer {tok1}"}
    h2 = {"Authorization": f"Bearer {tok2}"}

    async with AsyncSessionLocal() as session:
        prod = await session.scalar(select(Product).where(Product.slug == "boxy-poplin-overshirt"))
        assert prod is not None
        w_item = await create_manual_wardrobe_item(
            session,
            c1,
            WardrobeManualCreateIn(
                category="Trousers",
                garment_type="Wool Trouser",
                name="Owned Charcoal Trouser",
                dominant_colors=["Charcoal"],
            ),
        )
        stylist_res = await generate_stylist_recommendations(
            session, c1, StylistRecommendIn(prompt="Dinner date outfit")
        )
        stylist_outfit_id = stylist_res.outfits[0].outfit_id

        # 1. Mocked success + idempotency
        mock_ok = _MockSuccessProvider()
        idem = f"viz-idem-{uuid.uuid4()}"
        v1 = await generate_outfit_visualization(
            session,
            c1,
            VisualizerGenerateIn(
                title="Dinner Look",
                stylist_outfit_id=stylist_outfit_id,
                product_ids=[prod.id],
                wardrobe_item_ids=[w_item.id],
                idempotency_key=idem,
            ),
            provider=mock_ok,
        )
        assert v1.generation_status == "GENERATED"
        assert v1.is_ai_generated is True
        assert v1.generated_image_url is not None
        assert mock_ok.calls == 1

        # Retry with same idempotency_key must NOT call provider again
        v1_dup = await generate_outfit_visualization(
            session,
            c1,
            VisualizerGenerateIn(
                title="Dinner Look",
                product_ids=[prod.id],
                idempotency_key=idem,
            ),
            provider=mock_ok,
        )
        assert v1_dup.id == v1.id
        assert mock_ok.calls == 1

        # 2. Timeout & Quota exhaustion degrade gracefully to FALLBACK_COMPOSITION
        v_to = await generate_outfit_visualization(
            session,
            c1,
            VisualizerGenerateIn(title="Timeout Fallback", product_ids=[prod.id]),
            provider=_MockTimeoutProvider(),
        )
        assert v_to.generation_status == "FALLBACK_COMPOSITION"
        assert v_to.is_ai_generated is False
        assert len(v_to.resolved_items) == 1

        v_q = await generate_outfit_visualization(
            session,
            c1,
            VisualizerGenerateIn(title="Quota Fallback", product_ids=[prod.id]),
            provider=_MockQuotaProvider(),
        )
        assert v_q.generation_status == "FALLBACK_COMPOSITION"
        assert v_q.is_ai_generated is False

    # 3. API ownership, private image access, save, history, delete, invalid ref
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Owner can fetch private generated image
        img_resp = await client.get(v1.generated_image_url, headers=h1)
        assert img_resp.status_code == 200
        assert "private" in img_resp.headers.get("cache-control", "")

        # Another customer gets 403 on image, detail, save, delete, and composing with c1's wardrobe item
        assert (await client.get(v1.generated_image_url, headers=h2)).status_code == 403
        assert (await client.get(f"/api/v1/intelligence/visualizer/{v1.id}", headers=h2)).status_code == 403
        assert (await client.post(f"/api/v1/intelligence/visualizer/{v1.id}/save", headers=h2)).status_code == 403
        assert (await client.delete(f"/api/v1/intelligence/visualizer/{v1.id}", headers=h2)).status_code == 403
        assert (
            await client.post(
                "/api/v1/intelligence/visualizer/compose",
                headers=h2,
                json={"wardrobe_item_ids": [w_item.id]},
            )
        ).status_code == 403

        # Invalid product ref returns 400
        bad_prod = await client.post(
            "/api/v1/intelligence/visualizer/compose",
            headers=h1,
            json={"product_ids": ["nonexistent-product-id"]},
        )
        assert bad_prod.status_code == 400

        # Save + history + delete
        saved = await client.post(f"/api/v1/intelligence/visualizer/{v1.id}/save", headers=h1)
        assert saved.status_code == 200
        assert saved.json()["is_saved"] is True

        hist = await client.get("/api/v1/intelligence/visualizer/history", headers=h1)
        assert hist.status_code == 200
        assert len(hist.json()) >= 3

        deleted = await client.delete(f"/api/v1/intelligence/visualizer/{v1.id}", headers=h1)
        assert deleted.status_code == 204
        assert (await client.get(f"/api/v1/intelligence/visualizer/{v1.id}", headers=h1)).status_code == 404
