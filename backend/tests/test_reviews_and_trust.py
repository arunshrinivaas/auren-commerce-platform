"""Comprehensive tests for Customer Ratings, Reviews, Media Security, and Moderation."""

import struct
import zlib

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.commerce.models import Customer, Product, ProductReview, ProductVariant
from app.commerce.seed_catalogue_60 import seed_catalogue_60


def _make_minimal_png_with_text(width: int = 120, height: int = 120) -> bytes:
    """Construct a valid minimal RGB PNG with a tEXt metadata chunk to verify stripping."""
    def chunk(ctype: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw_scanlines = b"".join(b"\x00" + (b"\x80\x80\x80" * width) for _ in range(height))
    idat = zlib.compress(raw_scanlines)
    text_chunk = chunk(b"tEXt", b"Comment\x00SecretCameraGPS")
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + text_chunk + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


async def _register_and_login(client: AsyncClient, email: str, first: str, last: str) -> str:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": first, "last_name": last},
    )
    assert reg.status_code in (200, 201), reg.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert login.status_code == 200, login.text
    return login.json()["token"]["access_token"]


async def _buy_product(client: AsyncClient, token: str, email: str, variant_id: str) -> None:
    headers = {"Authorization": f"Bearer {token}"}
    add = await client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_id, "quantity": 1},
        headers=headers,
    )
    assert add.status_code == 200, add.text
    chk = await client.post(
        "/api/v1/checkout",
        json={
            "email": email,
            "shipping_address": {
                "recipient_name": "Buyer Test",
                "phone": "9999999999",
                "line1": "12 MG Road",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560001",
                "country": "IN",
            },
            "same_as_shipping": True,
        },
        headers=headers,
    )
    assert chk.status_code in (200, 201), chk.text


@pytest.mark.asyncio
async def test_reviews_end_to_end_authenticity_media_and_moderation(
    client: AsyncClient,
    test_session_factory,
) -> None:
    # Seed 50 COMING_SOON products alongside APPROVED ones
    async with test_session_factory() as session:
        await seed_catalogue_60(session)
        approved_prod = await session.scalar(
            select(Product).where(Product.approval_status == "APPROVED")
        )
        assert approved_prod is not None
        variant = await session.scalar(
            select(ProductVariant).where(
                ProductVariant.product_id == approved_prod.id,
                ProductVariant.stock_quantity > 5,
            )
        )
        assert variant is not None
        slug = approved_prod.slug
        variant_id = variant.id

    buyer1_token = await _register_and_login(client, "buyer1@example.com", "Aarav", "Mehta")
    buyer2_token = await _register_and_login(client, "buyer2@example.com", "Rohan", "Kapoor")
    non_buyer_token = await _register_and_login(client, "nonbuyer@example.com", "Vikram", "Shah")
    mod_token = await _register_and_login(client, "curator@example.com", "Curator", "User")

    # Promote curator user directly in test DB
    async with test_session_factory() as session:
        mod = await session.scalar(select(Customer).where(Customer.email == "curator@example.com"))
        assert mod is not None
        mod.role = "CURATOR"
        await session.commit()

    # 1. Ineligible customer rejected (403)
    inelig = await client.post(
        f"/api/v1/products/{slug}/reviews",
        json={"rating": 5, "title": "Great", "body": "Never bought it though, testing block."},
        headers={"Authorization": f"Bearer {non_buyer_token}"},
    )
    assert inelig.status_code == 403, f"Expected 403, got {inelig.status_code}"

    # 2. COMING_SOON product rejects reviews (403) and returns 0/null summary
    cs_get = await client.get("/api/v1/products/daily-facial-cleanser/reviews")
    assert cs_get.status_code == 200
    assert cs_get.json()["is_coming_soon"] is True
    assert cs_get.json()["total_reviews"] == 0
    assert cs_get.json()["average_rating"] is None

    cs_post = await client.post(
        "/api/v1/products/daily-facial-cleanser/reviews",
        json={"rating": 5, "title": "Concept", "body": "Trying to review a coming soon item."},
        headers={"Authorization": f"Bearer {buyer1_token}"},
    )
    assert cs_post.status_code == 403

    # 3. Buyer 1 & Buyer 2 complete purchases
    await _buy_product(client, buyer1_token, "buyer1@example.com", variant_id)
    await _buy_product(client, buyer2_token, "buyer2@example.com", variant_id)

    # 4. Buyer 1 submits 5-star review + attributes + fit feedback
    r1 = await client.post(
        f"/api/v1/products/{slug}/reviews",
        json={
            "rating": 5,
            "title": "Architectural drape and crisp cotton",
            "body": "The fabric weight is substantial and stitching is clean. Fits true to size.",
            "fit_feedback": "TRUE_TO_SIZE",
            "attributes": {"quality_rating": 5, "fit_rating": 5, "comfort_rating": 5, "value_rating": 4},
        },
        headers={"Authorization": f"Bearer {buyer1_token}"},
    )
    assert r1.status_code == 201, r1.text
    r1_data = r1.json()
    assert r1_data["verified_purchase"] is True
    assert r1_data["attributes"]["positive_themes"]
    r1_id = r1_data["id"]

    # 5. Duplicate review for same purchase rejected (409)
    dup = await client.post(
        f"/api/v1/products/{slug}/reviews",
        json={"rating": 4, "title": "Second try", "body": "Trying to review the same order item twice."},
        headers={"Authorization": f"Bearer {buyer1_token}"},
    )
    assert dup.status_code == 409

    # 6. Buyer 2 submits genuine 1-star negative review (must publish and aggregate honestly)
    r2 = await client.post(
        f"/api/v1/products/{slug}/reviews",
        json={
            "rating": 1,
            "title": "Runs small in the shoulders",
            "body": "Expected a looser cut, felt tight across the back and stitching had a loose thread.",
            "fit_feedback": "RUNS_SMALL",
            "attributes": {"quality_rating": 2, "fit_rating": 1, "comfort_rating": 2, "value_rating": 2},
        },
        headers={"Authorization": f"Bearer {buyer2_token}"},
    )
    assert r2.status_code == 201, r2.text

    summary = await client.get(f"/api/v1/products/{slug}/reviews")
    assert summary.status_code == 200
    sdata = summary.json()
    assert sdata["total_reviews"] == 2
    assert sdata["average_rating"] == 3.0
    assert sdata["distribution"]["5"] == 1
    assert sdata["distribution"]["1"] == 1
    assert sdata["fit_breakdown"]["TRUE_TO_SIZE"] == 1
    assert sdata["fit_breakdown"]["RUNS_SMALL"] == 1

    # 7. Helpful vote idempotency
    v1 = await client.post(f"/api/v1/reviews/{r1_id}/vote", headers={"Authorization": f"Bearer {non_buyer_token}"})
    v2 = await client.post(f"/api/v1/reviews/{r1_id}/vote", headers={"Authorization": f"Bearer {non_buyer_token}"})
    assert v1.status_code == 200 and v1.json()["helpful_count"] == 1
    assert v2.status_code == 200 and v2.json()["helpful_count"] == 1

    # 8. Ownership check on edit
    edit_fail = await client.patch(
        f"/api/v1/reviews/{r1_id}",
        json={"title": "Hacked title"},
        headers={"Authorization": f"Bearer {buyer2_token}"},
    )
    assert edit_fail.status_code == 403
    edit_ok = await client.patch(
        f"/api/v1/reviews/{r1_id}",
        json={"title": "Updated architectural drape"},
        headers={"Authorization": f"Bearer {buyer1_token}"},
    )
    assert edit_ok.status_code == 200
    assert edit_ok.json()["edited_at"] is not None

    # 9. Photo upload: rejects invalid file, strips tEXt/EXIF from valid PNG, defaults PENDING_REVIEW
    bad_up = await client.post(
        f"/api/v1/reviews/{r1_id}/media",
        files={"file": ("evil.png", b"not-a-png", "image/png")},
        headers={"Authorization": f"Bearer {buyer1_token}"},
    )
    assert bad_up.status_code == 400

    png_bytes = _make_minimal_png_with_text()
    assert b"SecretCameraGPS" in png_bytes
    good_up = await client.post(
        f"/api/v1/reviews/{r1_id}/media",
        files={"file": ("fit.png", png_bytes, "image/png")},
        headers={"Authorization": f"Bearer {buyer1_token}"},
    )
    assert good_up.status_code == 201, good_up.text
    media_id = good_up.json()["id"]
    assert good_up.json()["moderation_status"] == "PENDING_REVIEW"
    assert good_up.json()["exif_stripped"] is True

    # Public cannot see unapproved media file (403)
    pub_media = await client.get(f"/api/v1/review-media/{media_id}/file")
    assert pub_media.status_code == 403

    # Curator approves media -> public can load stripped file without SecretCameraGPS
    mod_media = await client.post(
        f"/api/v1/review-media/{media_id}/moderate",
        json={"moderation_status": "APPROVED", "notes": "Clean garment photo"},
        headers={"Authorization": f"Bearer {mod_token}"},
    )
    assert mod_media.status_code == 200
    pub_media_ok = await client.get(f"/api/v1/review-media/{media_id}/file")
    assert pub_media_ok.status_code == 200
    assert b"SecretCameraGPS" not in pub_media_ok.content

    # 10. Official AUREN response (customer forbidden 403; curator allowed 200)
    resp_forbid = await client.post(
        f"/api/v1/reviews/{r1_id}/response",
        json={"body": "Fake brand reply"},
        headers={"Authorization": f"Bearer {buyer1_token}"},
    )
    assert resp_forbid.status_code == 403

    resp_ok = await client.post(
        f"/api/v1/reviews/{r1_id}/response",
        json={"body": "Thank you for sharing your tailoring feedback."},
        headers={"Authorization": f"Bearer {mod_token}"},
    )
    assert resp_ok.status_code == 200

    # 11. Reporting & Moderation (HIDDEN removes from public aggregate)
    rep = await client.post(
        f"/api/v1/reviews/{r2.json()['id']}/report",
        json={"reason": "OTHER", "details": "Test report"},
        headers={"Authorization": f"Bearer {buyer1_token}"},
    )
    assert rep.status_code == 200

    hide = await client.post(
        f"/api/v1/reviews/{r2.json()['id']}/moderate",
        json={"status": "HIDDEN", "notes": "Temporarily hidden during inspection"},
        headers={"Authorization": f"Bearer {mod_token}"},
    )
    assert hide.status_code == 200
    after_hide = await client.get(f"/api/v1/products/{slug}/reviews")
    assert after_hide.json()["total_reviews"] == 1
    assert after_hide.json()["average_rating"] == 5.0
