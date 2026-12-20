"""Milestone 13.1 tests: Digital Wardrobe, private image storage, consent, vision & outfits."""

from __future__ import annotations

import struct
import uuid
import zlib
from datetime import datetime, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.commerce.database import AsyncSessionLocal
from app.commerce.models import Customer, Order, OrderItem, Product, ProductVariant
from app.core.security import create_access_token
from app.main import app


def _make_png_bytes(width: int = 240, height: int = 320, color: tuple[int, int, int] = (40, 40, 42)) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    row = b"\x00" + bytes(color) * width
    idat = zlib.compress(row * height)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


async def _create_customer(email: str) -> tuple[Customer, str]:
    async with AsyncSessionLocal() as session:
        existing = await session.scalar(select(Customer).where(Customer.email == email))
        if existing is not None:
            return existing, create_access_token(existing.id, {"role": existing.role})[0]
        now = datetime.now(timezone.utc)
        c = Customer(
            id=str(uuid.uuid4()),
            email=email,
            first_name="Wardrobe",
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
async def test_wardrobe_consent_upload_confirm_privacy_and_outfits() -> None:
    c1, tok1 = await _create_customer(f"wd1-{uuid.uuid4()}@example.com")
    c2, tok2 = await _create_customer(f"wd2-{uuid.uuid4()}@example.com")
    h1 = {"Authorization": f"Bearer {tok1}"}
    h2 = {"Authorization": f"Bearer {tok2}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        png = _make_png_bytes()

        # 1. Upload rejected without WARDROBE_STORAGE consent
        no_consent = await client.post(
            "/api/v1/intelligence/wardrobe/items/upload",
            headers=h1,
            files={"file": ("shirt.png", png, "image/png")},
            data={"hint_name": "Warm White Overshirt"},
        )
        assert no_consent.status_code == 403

        # 2. Grant WARDROBE_STORAGE consent
        consent_resp = await client.post(
            "/api/v1/account/consents",
            headers=h1,
            json={"consent_type": "WARDROBE_STORAGE", "granted": True, "policy_version": "2026-12"},
        )
        assert consent_resp.status_code in (200, 201)

        # 3. Invalid MIME & undersized image rejected
        bad_mime = await client.post(
            "/api/v1/intelligence/wardrobe/items/upload",
            headers=h1,
            files={"file": ("bad.txt", b"hello", "text/plain")},
        )
        assert bad_mime.status_code == 400

        too_small = await client.post(
            "/api/v1/intelligence/wardrobe/items/upload",
            headers=h1,
            files={"file": ("tiny.png", _make_png_bytes(40, 40), "image/png")},
        )
        assert too_small.status_code == 400

        # 4. Valid upload succeeds with unconfirmed material & private image
        up = await client.post(
            "/api/v1/intelligence/wardrobe/items/upload",
            headers=h1,
            files={"file": ("overshirt.png", png, "image/png")},
            data={"hint_name": "Warm White Overshirt"},
        )
        assert up.status_code == 201
        item = up.json()
        assert item["processing_status"] in ("PENDING_CONFIRMATION", "VISION_FALLBACK")
        assert item["attributes"]["material_confirmed"] is False
        assert item["attributes"]["customer_confirmed"] is False
        assert len(item["images"]) == 1
        img_url = item["images"][0]["url"]

        # 5. Private image accessible to owner, forbidden to another customer
        own_img = await client.get(img_url, headers=h1)
        assert own_img.status_code == 200
        assert "private" in own_img.headers.get("cache-control", "")

        other_img = await client.get(img_url, headers=h2)
        assert other_img.status_code == 403

        # 6. Duplicate upload sets duplicate_warning=True
        dup = await client.post(
            "/api/v1/intelligence/wardrobe/items/upload",
            headers=h1,
            files={"file": ("overshirt2.png", png, "image/png")},
            data={"hint_name": "Duplicate Overshirt"},
        )
        assert dup.status_code == 201
        assert dup.json()["duplicate_warning"] is True
        dup_id = dup.json()["id"]

        # 7. Confirm AI classification
        conf = await client.post(
            f"/api/v1/intelligence/wardrobe/items/{item['id']}/confirm",
            headers=h1,
            json={
                "category": "Shirts",
                "garment_type": "Overshirt",
                "name": "Warm White Overshirt",
                "dominant_colors": ["Warm White"],
                "pattern": "Solid",
                "silhouette": "Boxy",
                "style": "Minimal",
                "material": "Cotton Poplin",
                "material_confirmed": True,
            },
        )
        assert conf.status_code == 200
        assert conf.json()["processing_status"] == "CONFIRMED"
        assert conf.json()["attributes"]["material_confirmed"] is True

        # 8. Cross-customer item access/edit/delete rejected
        assert (await client.get(f"/api/v1/intelligence/wardrobe/items/{item['id']}", headers=h2)).status_code == 403
        assert (await client.delete(f"/api/v1/intelligence/wardrobe/items/{item['id']}", headers=h2)).status_code == 403

        # 9. Manual item + Outfit collection CRUD
        manual = await client.post(
            "/api/v1/intelligence/wardrobe/items",
            headers=h1,
            json={
                "category": "Trousers",
                "garment_type": "Pleated Trouser",
                "name": "Charcoal Wool Trouser",
                "dominant_colors": ["Charcoal"],
            },
        )
        assert manual.status_code == 201
        manual_id = manual.json()["id"]

        outfit = await client.post(
            "/api/v1/intelligence/wardrobe/outfits",
            headers=h1,
            json={
                "name": "Studio Uniform",
                "occasion": "Work",
                "wardrobe_item_ids": [item["id"], manual_id],
            },
        )
        assert outfit.status_code == 201
        assert len(outfit.json()["items"]) == 2
        outfit_id = outfit.json()["id"]

        # Cross-customer outfit delete rejected
        assert (await client.delete(f"/api/v1/intelligence/wardrobe/outfits/{outfit_id}", headers=h2)).status_code == 403
        assert (await client.delete(f"/api/v1/intelligence/wardrobe/outfits/{outfit_id}", headers=h1)).status_code == 204

        # 10. Delete duplicate item removes private image file
        assert (await client.delete(f"/api/v1/intelligence/wardrobe/items/{dup_id}", headers=h1)).status_code == 204
        assert (await client.get(f"/api/v1/intelligence/wardrobe/items/{dup_id}", headers=h1)).status_code == 404


@pytest.mark.asyncio
async def test_verified_order_to_wardrobe_association() -> None:
    c1, tok1 = await _create_customer(f"wd-ord1-{uuid.uuid4()}@example.com")
    c2, tok2 = await _create_customer(f"wd-ord2-{uuid.uuid4()}@example.com")

    async with AsyncSessionLocal() as session:
        prod = await session.scalar(select(Product).where(Product.slug == "boxy-poplin-overshirt"))
        assert prod is not None
        var = await session.scalar(select(ProductVariant).where(ProductVariant.product_id == prod.id))
        assert var is not None
        now = datetime.now(timezone.utc)
        ord_id = str(uuid.uuid4())
        oi_id = str(uuid.uuid4())
        session.add(
            Order(
                id=ord_id,
                order_number=f"AUR-WD-{uuid.uuid4().hex[:6].upper()}",
                customer_id=c1.id,
                email=c1.email,
                status="CONFIRMED",
                payment_status="SIMULATED_PAID",
                currency="INR",
                subtotal_paise=prod.price_paise,
                shipping_paise=0,
                tax_paise=0,
                total_paise=prod.price_paise,
                shipping_method="STANDARD",
                shipping_address_json="{}",
                billing_address_json="{}",
                created_at=now,
                updated_at=now,
            )
        )
        session.add(
            OrderItem(
                id=oi_id,
                order_id=ord_id,
                product_id=prod.id,
                variant_id=var.id,
                sku=var.sku,
                product_name=prod.name,
                variant_label=f"{var.color_name} · {var.size}",
                quantity=1,
                unit_price_paise=prod.price_paise,
                line_total_paise=prod.price_paise,
                fulfilment_status="DELIVERED",
                delivered_at=now,
            )
        )
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Another customer cannot claim c1's order item
        bad = await client.post(
            "/api/v1/intelligence/wardrobe/from-order-item",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"order_item_id": oi_id},
        )
        assert bad.status_code == 403

        # Arbitrary non-existent order item rejected
        fake = await client.post(
            "/api/v1/intelligence/wardrobe/from-order-item",
            headers={"Authorization": f"Bearer {tok1}"},
            json={"order_item_id": "nonexistent-order-item"},
        )
        assert fake.status_code == 400

        # Owner succeeds
        ok = await client.post(
            "/api/v1/intelligence/wardrobe/from-order-item",
            headers={"Authorization": f"Bearer {tok1}"},
            json={"order_item_id": oi_id},
        )
        assert ok.status_code == 201
        assert ok.json()["source_type"] == "AUREN_PURCHASED"
        assert ok.json()["product_id"] == prod.id
