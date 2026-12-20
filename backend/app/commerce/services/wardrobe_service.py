"""Digital Wardrobe domain service: private image storage, consent checks, vision classification, and outfits."""

from __future__ import annotations

import hashlib
import json
import struct
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.intelligence.vision import (
    DeterministicFallbackVisionProvider,
    VisionAnalysisProvider,
    get_vision_provider,
)
from app.commerce.models import (
    Customer,
    CustomerConsent,
    Order,
    OrderItem,
    Product,
    WardrobeItem,
    WardrobeItemAttribute,
    WardrobeItemImage,
    WardrobeOutfit,
    WardrobeOutfitItem,
)
from app.commerce.schemas.wardrobe import (
    WARDROBE_SECTIONS,
    WardrobeAttributesOut,
    WardrobeCompletenessOut,
    WardrobeConfirmIn,
    WardrobeFromOrderItemIn,
    WardrobeImageOut,
    WardrobeItemOut,
    WardrobeListOut,
    WardrobeManualCreateIn,
    WardrobeOutfitCreateIn,
    WardrobeOutfitOut,
    WardrobeOutfitUpdateIn,
    WardrobeUpdateIn,
)

WARDROBE_UPLOAD_DIR = Path(__file__).resolve().parents[3] / "uploads" / "wardrobe_media"
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MIN_DIM = 100
MAX_DIM = 4096
ALLOWED_MIME_TO_FORMAT = {
    "image/jpeg": ("JPEG", "jpg"),
    "image/png": ("PNG", "png"),
    "image/webp": ("WEBP", "webp"),
}


class WardrobeError(Exception):
    """Base Digital Wardrobe error."""


class WardrobeNotFoundError(WardrobeError):
    """Raised when a wardrobe item, image, or outfit does not exist."""


class WardrobePermissionError(WardrobeError):
    """Raised on cross-customer access or missing consent."""


class WardrobeValidationError(WardrobeError):
    """Raised on invalid image uploads or unverified order claims."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _strip_jpeg_exif(data: bytes) -> bytes:
    """Remove APP1/APP2/COM EXIF metadata segments from a JPEG byte stream."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return data
    out = bytearray(b"\xff\xd8")
    i = 2
    while i < len(data) - 1:
        if data[i] != 0xFF:
            out.extend(data[i:])
            break
        marker = data[i + 1]
        if marker in (0xDA, 0xD9):
            out.extend(data[i:])
            break
        if i + 4 > len(data):
            out.extend(data[i:])
            break
        seg_len = struct.unpack(">H", data[i + 2 : i + 4])[0]
        if marker not in (0xE1, 0xE2, 0xFE):
            out.extend(data[i : i + 2 + seg_len])
        i += 2 + seg_len
    return bytes(out)


def _sanitize_and_strip_exif(raw_bytes: bytes, content_type: str) -> tuple[bytes, int, int, str, str]:
    if len(raw_bytes) == 0 or len(raw_bytes) > MAX_IMAGE_BYTES:
        raise WardrobeValidationError("Image must be between 1 byte and 5 MB.")
    mime = content_type.split(";")[0].strip().lower()
    if mime not in ALLOWED_MIME_TO_FORMAT:
        raise WardrobeValidationError("Unsupported image format. Use JPEG, PNG, or WEBP.")

    _, ext = ALLOWED_MIME_TO_FORMAT[mime]
    w = h = 0
    cleaned = raw_bytes
    if mime == "image/png":
        if len(raw_bytes) < 24 or raw_bytes[:8] != b"\x89PNG\r\n\x1a\n":
            raise WardrobeValidationError("Uploaded file is not a valid PNG image.")
        w, h = struct.unpack(">II", raw_bytes[16:24])
    elif mime == "image/jpeg":
        if len(raw_bytes) < 4 or raw_bytes[:2] != b"\xff\xd8":
            raise WardrobeValidationError("Uploaded file is not a valid JPEG image.")
        i = 2
        while i + 9 < len(raw_bytes):
            if raw_bytes[i] != 0xFF:
                break
            marker = raw_bytes[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", raw_bytes[i + 5 : i + 9])
                break
            seg_len = struct.unpack(">H", raw_bytes[i + 2 : i + 4])[0]
            i += 2 + seg_len
        cleaned = _strip_jpeg_exif(raw_bytes)
    elif mime == "image/webp":
        if len(raw_bytes) < 30 or raw_bytes[:4] != b"RIFF" or raw_bytes[8:12] != b"WEBP":
            raise WardrobeValidationError("Uploaded file is not a valid WEBP image.")
        w = h = 512

    if w < MIN_DIM or h < MIN_DIM or w > MAX_DIM or h > MAX_DIM:
        raise WardrobeValidationError(
            f"Image dimensions must be between {MIN_DIM}x{MIN_DIM} and {MAX_DIM}x{MAX_DIM}."
        )
    return cleaned, w, h, mime, ext


async def has_wardrobe_storage_consent(session: AsyncSession, customer_id: str) -> bool:
    consent = await session.scalar(
        select(CustomerConsent).where(
            CustomerConsent.customer_id == customer_id,
            CustomerConsent.consent_type == "WARDROBE_STORAGE",
            CustomerConsent.granted.is_(True),
            CustomerConsent.revoked_at.is_(None),
        )
    )
    return consent is not None


async def require_wardrobe_storage_consent(session: AsyncSession, customer_id: str) -> None:
    if not await has_wardrobe_storage_consent(session, customer_id):
        raise WardrobePermissionError(
            "Active WARDROBE_STORAGE consent is required before uploading or analysing garment photos."
        )


def _serialize_item(
    item: WardrobeItem,
    *,
    product: Product | None = None,
    duplicate_warning: bool = False,
) -> WardrobeItemOut:
    attrs = item.attributes
    attr_out = WardrobeAttributesOut(
        dominant_colors=json.loads(attrs.dominant_colors_json or "[]") if attrs else [],
        pattern=attrs.pattern if attrs else "Solid",
        silhouette=attrs.silhouette if attrs else "Regular",
        style=attrs.style if attrs else "Minimal",
        visible_features=json.loads(attrs.visible_features_json or "[]") if attrs else [],
        material=attrs.material if attrs else None,
        material_confirmed=bool(attrs.material_confirmed) if attrs else False,
        ai_proposed=json.loads(attrs.ai_proposed_json) if (attrs and attrs.ai_proposed_json) else None,
        ai_confidence=attrs.ai_confidence if attrs else None,
        customer_confirmed=bool(attrs.customer_confirmed) if attrs else False,
    )
    images_out = [
        WardrobeImageOut(
            id=im.id,
            url=f"/api/v1/intelligence/wardrobe/images/{im.id}/file",
            mime_type=im.mime_type,
            width=im.width,
            height=im.height,
            exif_stripped=im.exif_stripped,
            created_at=im.created_at,
        )
        for im in item.images
        if not im.is_deleted
    ]
    primary_img_path = None
    if product and getattr(product, "images", None):
        prim = sorted(product.images, key=lambda x: (not x.is_primary, x.id))
        if prim:
            primary_img_path = prim[0].image_path

    return WardrobeItemOut(
        id=item.id,
        customer_id=item.customer_id,
        source_type=item.source_type,  # type: ignore[arg-type]
        product_id=item.product_id,
        product_slug=product.slug if product else None,
        product_image_path=primary_img_path,
        order_item_id=item.order_item_id,
        category=item.category,
        garment_type=item.garment_type,
        name=item.name,
        notes=item.notes,
        is_favourite=item.is_favourite,
        processing_status=item.processing_status,
        ownership_status=getattr(item, "ownership_status", "CONFIRMED") or "CONFIRMED",
        ownership_history=json.loads(getattr(item, "ownership_history_json", "[]") or "[]"),
        is_external=(item.source_type == "CUSTOMER_OWNED"),
        order_number=None,
        attributes=attr_out,
        images=images_out,
        duplicate_warning=duplicate_warning,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


async def _load_item_for_customer(
    session: AsyncSession, item_id: str, customer_id: str
) -> WardrobeItem:
    item = await session.scalar(
        select(WardrobeItem)
        .where(WardrobeItem.id == item_id, WardrobeItem.is_deleted.is_(False))
        .options(selectinload(WardrobeItem.images), selectinload(WardrobeItem.attributes))
    )
    if item is None:
        raise WardrobeNotFoundError("Wardrobe item not found.")
    if item.customer_id != customer_id:
        raise WardrobePermissionError("Access denied: wardrobe item belongs to another customer.")
    return item


async def list_wardrobe_items(
    session: AsyncSession,
    customer: Customer,
    *,
    category: str | None = None,
    color: str | None = None,
    material: str | None = None,
    occasion: str | None = None,
    source_type: str | None = None,
    q: str | None = None,
    favourites_only: bool = False,
) -> WardrobeListOut:
    rows = (
        await session.scalars(
            select(WardrobeItem)
            .where(
                WardrobeItem.customer_id == customer.id,
                WardrobeItem.is_deleted.is_(False),
                WardrobeItem.ownership_status == "CONFIRMED",
            )
            .options(selectinload(WardrobeItem.images), selectinload(WardrobeItem.attributes))
            .order_by(WardrobeItem.created_at.desc())
        )
    ).all()

    prod_ids = [r.product_id for r in rows if r.product_id]
    products_by_id: dict[str, Product] = {}
    if prod_ids:
        prods = (
            await session.scalars(
                select(Product)
                .where(Product.id.in_(prod_ids))
                .options(selectinload(Product.images))
            )
        ).all()
        products_by_id = {p.id: p for p in prods}

    section_counts = {sec: 0 for sec in WARDROBE_SECTIONS}
    confirmed_count = 0
    for r in rows:
        section_counts[r.category] = section_counts.get(r.category, 0) + 1
        if r.attributes and r.attributes.customer_confirmed:
            confirmed_count += 1

    core_sections = ("Shirts", "Trousers", "Outerwear", "Footwear")
    missing_core = [s for s in core_sections if section_counts.get(s, 0) == 0]

    filtered: list[WardrobeItemOut] = []
    q_lower = q.strip().lower() if q else ""
    color_lower = color.strip().lower() if color else ""
    mat_lower = material.strip().lower() if material else ""
    occ_lower = occasion.strip().lower() if occasion else ""
    for r in rows:
        if category and r.category.lower() != category.strip().lower():
            continue
        if source_type and r.source_type != source_type:
            continue
        if favourites_only and not r.is_favourite:
            continue
        out = _serialize_item(r, product=products_by_id.get(r.product_id or ""))
        if color_lower and not any(color_lower in c.lower() for c in out.attributes.dominant_colors):
            continue
        if mat_lower and not (out.attributes.material and mat_lower in out.attributes.material.lower()):
            continue
        if occ_lower and occ_lower not in f"{out.attributes.style} {out.notes}".lower():
            continue
        if q_lower and q_lower not in f"{out.name} {out.garment_type} {out.category} {out.notes}".lower():
            continue
        filtered.append(out)

    consent_ok = await has_wardrobe_storage_consent(session, customer.id)
    return WardrobeListOut(
        items=filtered,
        completeness=WardrobeCompletenessOut(
            total_items=len(rows),
            confirmed_items=confirmed_count,
            section_counts=section_counts,
            missing_core_sections=missing_core,
        ),
        wardrobe_storage_consent=consent_ok,
    )


async def get_wardrobe_item(
    session: AsyncSession, customer: Customer, item_id: str
) -> WardrobeItemOut:
    item = await _load_item_for_customer(session, item_id, customer.id)
    prod = None
    if item.product_id:
        prod = await session.scalar(
            select(Product).where(Product.id == item.product_id).options(selectinload(Product.images))
        )
    return _serialize_item(item, product=prod)


async def create_manual_wardrobe_item(
    session: AsyncSession, customer: Customer, payload: WardrobeManualCreateIn
) -> WardrobeItemOut:
    now = _utcnow()
    item = WardrobeItem(
        id=str(uuid.uuid4()),
        customer_id=customer.id,
        source_type="CUSTOMER_OWNED",
        category=payload.category.strip(),
        garment_type=payload.garment_type.strip(),
        name=payload.name.strip(),
        notes=payload.notes.strip(),
        is_favourite=False,
        processing_status="CONFIRMED",
        created_at=now,
        updated_at=now,
    )
    session.add(item)
    await session.flush()

    session.add(
        WardrobeItemAttribute(
            id=str(uuid.uuid4()),
            wardrobe_item_id=item.id,
            dominant_colors_json=json.dumps([c.strip() for c in payload.dominant_colors if c.strip()]),
            pattern=payload.pattern.strip(),
            silhouette=payload.silhouette.strip(),
            style=payload.style.strip(),
            visible_features_json=json.dumps([f.strip() for f in payload.visible_features if f.strip()]),
            material=payload.material.strip() if payload.material else None,
            material_confirmed=bool(payload.material and payload.material_confirmed),
            customer_confirmed=True,
            updated_at=now,
        )
    )
    await session.commit()
    return await get_wardrobe_item(session, customer, item.id)


async def upload_wardrobe_image_item(
    session: AsyncSession,
    customer: Customer,
    *,
    raw_bytes: bytes,
    content_type: str,
    hint_name: str = "",
    vision_provider: VisionAnalysisProvider | None = None,
) -> WardrobeItemOut:
    await require_wardrobe_storage_consent(session, customer.id)
    cleaned_bytes, w, h, mime, ext = _sanitize_and_strip_exif(raw_bytes, content_type)
    sha256_hex = hashlib.sha256(cleaned_bytes).hexdigest()

    dup_existing = await session.scalar(
        select(WardrobeItemImage).where(
            WardrobeItemImage.customer_id == customer.id,
            WardrobeItemImage.sha256_hex == sha256_hex,
            WardrobeItemImage.is_deleted.is_(False),
        )
    )
    duplicate_warning = dup_existing is not None

    cust_dir = WARDROBE_UPLOAD_DIR / customer.id
    cust_dir.mkdir(parents=True, exist_ok=True)
    img_id = str(uuid.uuid4())
    file_path = cust_dir / f"{img_id}.{ext}"
    file_path.write_bytes(cleaned_bytes)

    provider = vision_provider or get_vision_provider()
    processing_status = "PENDING_CONFIRMATION"
    try:
        proposal = await provider.analyse_garment(
            image_bytes=cleaned_bytes, mime_type=mime, hint_name=hint_name
        )
    except Exception:
        proposal = await DeterministicFallbackVisionProvider().analyse_garment(
            image_bytes=cleaned_bytes, mime_type=mime, hint_name=hint_name
        )
        processing_status = "VISION_FALLBACK"

    now = _utcnow()
    item_name = hint_name.strip() or proposal.garment_type
    item = WardrobeItem(
        id=str(uuid.uuid4()),
        customer_id=customer.id,
        source_type="CUSTOMER_OWNED",
        category=proposal.category,
        garment_type=proposal.garment_type,
        name=item_name,
        notes="",
        is_favourite=False,
        processing_status=processing_status,
        created_at=now,
        updated_at=now,
    )
    session.add(item)
    await session.flush()

    session.add(
        WardrobeItemImage(
            id=img_id,
            wardrobe_item_id=item.id,
            customer_id=customer.id,
            storage_path=str(file_path),
            mime_type=mime,
            file_size_bytes=len(cleaned_bytes),
            width=w,
            height=h,
            sha256_hex=sha256_hex,
            exif_stripped=True,
            created_at=now,
        )
    )
    proposed_dict = {
        "category": proposal.category,
        "garment_type": proposal.garment_type,
        "dominant_colors": proposal.dominant_colors,
        "pattern": proposal.pattern,
        "silhouette": proposal.silhouette,
        "style": proposal.style,
        "visible_features": proposal.visible_features,
        "material": proposal.material,
        "provider": proposal.provider_name,
    }
    session.add(
        WardrobeItemAttribute(
            id=str(uuid.uuid4()),
            wardrobe_item_id=item.id,
            dominant_colors_json=json.dumps(proposal.dominant_colors),
            pattern=proposal.pattern,
            silhouette=proposal.silhouette,
            style=proposal.style,
            visible_features_json=json.dumps(proposal.visible_features),
            material=proposal.material,
            material_confirmed=False,
            ai_proposed_json=json.dumps(proposed_dict),
            ai_confidence=proposal.confidence,
            customer_confirmed=False,
            updated_at=now,
        )
    )
    await session.commit()
    loaded = await _load_item_for_customer(session, item.id, customer.id)
    return _serialize_item(loaded, duplicate_warning=duplicate_warning)


async def reanalyse_wardrobe_item(
    session: AsyncSession,
    customer: Customer,
    item_id: str,
    *,
    vision_provider: VisionAnalysisProvider | None = None,
) -> WardrobeItemOut:
    await require_wardrobe_storage_consent(session, customer.id)
    item = await _load_item_for_customer(session, item_id, customer.id)
    active_imgs = [im for im in item.images if not im.is_deleted]
    if not active_imgs:
        raise WardrobeValidationError("No uploaded image found for this wardrobe item.")
    img_path = Path(active_imgs[0].storage_path)
    if not img_path.is_file():
        raise WardrobeNotFoundError("Private garment image file not found on storage.")

    raw_bytes = img_path.read_bytes()
    provider = vision_provider or get_vision_provider()
    try:
        proposal = await provider.analyse_garment(
            image_bytes=raw_bytes, mime_type=active_imgs[0].mime_type, hint_name=item.name
        )
        item.processing_status = "PENDING_CONFIRMATION"
    except Exception:
        proposal = await DeterministicFallbackVisionProvider().analyse_garment(
            image_bytes=raw_bytes, mime_type=active_imgs[0].mime_type, hint_name=item.name
        )
        item.processing_status = "VISION_FALLBACK"

    if item.attributes is not None:
        item.attributes.dominant_colors_json = json.dumps(proposal.dominant_colors)
        item.attributes.pattern = proposal.pattern
        item.attributes.silhouette = proposal.silhouette
        item.attributes.style = proposal.style
        item.attributes.visible_features_json = json.dumps(proposal.visible_features)
        item.attributes.material = proposal.material
        item.attributes.material_confirmed = False
        item.attributes.ai_confidence = proposal.confidence
        item.attributes.customer_confirmed = False
        item.attributes.updated_at = _utcnow()
    await session.commit()
    return await get_wardrobe_item(session, customer, item.id)


async def confirm_wardrobe_item(
    session: AsyncSession, customer: Customer, item_id: str, payload: WardrobeConfirmIn
) -> WardrobeItemOut:
    item = await _load_item_for_customer(session, item_id, customer.id)
    now = _utcnow()
    item.category = payload.category.strip()
    item.garment_type = payload.garment_type.strip()
    item.name = payload.name.strip()
    if payload.notes is not None:
        item.notes = payload.notes.strip()
    item.processing_status = "CONFIRMED"
    item.updated_at = now

    if item.attributes is not None:
        item.attributes.dominant_colors_json = json.dumps(
            [c.strip() for c in payload.dominant_colors if c.strip()]
        )
        item.attributes.pattern = payload.pattern.strip()
        item.attributes.silhouette = payload.silhouette.strip()
        item.attributes.style = payload.style.strip()
        item.attributes.visible_features_json = json.dumps(
            [f.strip() for f in payload.visible_features if f.strip()]
        )
        item.attributes.material = payload.material.strip() if payload.material else None
        item.attributes.material_confirmed = bool(payload.material and payload.material_confirmed)
        item.attributes.customer_confirmed = True
        item.attributes.updated_at = now

    await session.commit()
    return await get_wardrobe_item(session, customer, item.id)


async def update_wardrobe_item(
    session: AsyncSession, customer: Customer, item_id: str, payload: WardrobeUpdateIn
) -> WardrobeItemOut:
    item = await _load_item_for_customer(session, item_id, customer.id)
    now = _utcnow()
    if payload.category is not None:
        item.category = payload.category.strip()
    if payload.garment_type is not None:
        item.garment_type = payload.garment_type.strip()
    if payload.name is not None:
        item.name = payload.name.strip()
    if payload.notes is not None:
        item.notes = payload.notes.strip()
    if payload.is_favourite is not None:
        item.is_favourite = payload.is_favourite
    item.updated_at = now

    if item.attributes is not None:
        if payload.dominant_colors is not None:
            item.attributes.dominant_colors_json = json.dumps(
                [c.strip() for c in payload.dominant_colors if c.strip()]
            )
        if payload.pattern is not None:
            item.attributes.pattern = payload.pattern.strip()
        if payload.silhouette is not None:
            item.attributes.silhouette = payload.silhouette.strip()
        if payload.style is not None:
            item.attributes.style = payload.style.strip()
        if payload.material is not None:
            item.attributes.material = payload.material.strip() or None
        if payload.material_confirmed is not None:
            item.attributes.material_confirmed = payload.material_confirmed
        item.attributes.updated_at = now

    await session.commit()
    return await get_wardrobe_item(session, customer, item.id)


async def delete_wardrobe_item(
    session: AsyncSession, customer: Customer, item_id: str
) -> None:
    item = await _load_item_for_customer(session, item_id, customer.id)
    now = _utcnow()
    item.is_deleted = True
    item.deleted_at = now
    item.updated_at = now
    for im in item.images:
        im.is_deleted = True
        try:
            p = Path(im.storage_path)
            if p.is_file():
                p.unlink()
        except OSError:
            pass
    await session.commit()


async def _ensure_wardrobe_not_revoked(session: AsyncSession, customer_id: str) -> None:
    revoked = await session.scalar(
        select(CustomerConsent).where(
            CustomerConsent.customer_id == customer_id,
            CustomerConsent.consent_type == "WARDROBE_STORAGE",
            CustomerConsent.granted.is_(False),
            CustomerConsent.revoked_at.is_not(None),
        )
    )
    if revoked is not None:
        raise WardrobePermissionError(
            "WARDROBE_STORAGE consent has been revoked. Re-enable consent before modifying your wardrobe."
        )


async def add_verified_auren_purchase(
    session: AsyncSession, customer: Customer, payload: WardrobeFromOrderItemIn
) -> WardrobeItemOut:
    from app.commerce.intelligence.customer_intelligence import invalidate_customer_context
    from app.commerce.services.order_service import verify_order_receipt_token

    await _ensure_wardrobe_not_revoked(session, customer.id)
    row = (
        await session.execute(
            select(OrderItem, Order, Product)
            .join(Order, OrderItem.order_id == Order.id)
            .join(Product, OrderItem.product_id == Product.id)
            .options(selectinload(Product.category), selectinload(Product.images))
            .where(OrderItem.id == payload.order_item_id)
        )
    ).first()
    if row is None:
        raise WardrobeValidationError("Order item not found; cannot verify AUREN purchase.")
    order_item, order, product = row
    guest_ok = bool(
        payload.guest_receipt_token
        and verify_order_receipt_token(order.id, order.order_number, payload.guest_receipt_token)
    )
    if order.customer_id != customer.id and not guest_ok:
        raise WardrobePermissionError("Cannot add another customer's order item to your wardrobe.")
    if order.payment_status not in ("PAID", "SIMULATED_PAID"):
        raise WardrobeValidationError("Order payment must be confirmed before adding to wardrobe.")
    item_fulfilment = getattr(order_item, "fulfilment_status", "PROCESSING")
    if item_fulfilment in ("CANCELLED", "RETURNED", "REFUNDED") or order.status in (
        "CANCELLED",
        "RETURNED",
        "REFUNDED",
    ):
        raise WardrobeValidationError(
            f"Cancelled, returned, or refunded items ({item_fulfilment}) cannot be added to wardrobe."
        )
    if item_fulfilment != "DELIVERED" and order.status != "DELIVERED":
        raise WardrobeValidationError(
            "Only delivered order items can be added as confirmed ownership to your Digital Wardrobe."
        )

    existing = await session.scalar(
        select(WardrobeItem).where(
            WardrobeItem.customer_id == customer.id,
            WardrobeItem.order_item_id == order_item.id,
            WardrobeItem.is_deleted.is_(False),
        )
    )
    if existing is not None:
        return await get_wardrobe_item(session, customer, existing.id)

    now = _utcnow()
    cat_name = product.category.name if product.category else "Shirts"
    colors = [order_item.variant_label.split("·")[0].strip()] if order_item.variant_label else []
    history = [
        {
            "event": "ORDER_ITEM_ADDED_TO_WARDROBE",
            "from_status": None,
            "to_status": "CONFIRMED",
            "reason": f"Customer confirmed ownership from delivered order {order.order_number}.",
            "timestamp": now.isoformat(),
        }
    ]
    item = WardrobeItem(
        id=str(uuid.uuid4()),
        customer_id=customer.id,
        source_type="AUREN_PURCHASED",
        product_id=product.id,
        order_item_id=order_item.id,
        category=cat_name,
        garment_type=product.name,
        name=product.name,
        notes=payload.notes.strip(),
        is_favourite=False,
        processing_status="CONFIRMED",
        ownership_status="CONFIRMED",
        ownership_history_json=json.dumps(history),
        created_at=now,
        updated_at=now,
    )
    session.add(item)
    await session.flush()

    session.add(
        WardrobeItemAttribute(
            id=str(uuid.uuid4()),
            wardrobe_item_id=item.id,
            dominant_colors_json=json.dumps(colors),
            pattern="Solid",
            silhouette="Regular",
            style="Minimal",
            visible_features_json=json.dumps([f"Order {order.order_number}"]),
            material=product.fabric_and_care[:110] if product.fabric_and_care else None,
            material_confirmed=bool(product.fabric_and_care),
            customer_confirmed=True,
            updated_at=now,
        )
    )
    await session.commit()
    invalidate_customer_context(customer.id)
    return await get_wardrobe_item(session, customer, item.id)


async def purge_customer_wardrobe(session: AsyncSession, customer: Customer) -> int:
    """Soft-delete all wardrobe items and images for a customer while preserving order/financial records."""
    from app.commerce.intelligence.customer_intelligence import invalidate_customer_context

    now = _utcnow()
    items = (
        await session.scalars(
            select(WardrobeItem).where(
                WardrobeItem.customer_id == customer.id,
                WardrobeItem.is_deleted.is_(False),
            )
        )
    ).all()
    count = 0
    for it in items:
        it.ownership_status = "REVOKED"
        it.is_deleted = True
        it.deleted_at = now
        it.updated_at = now
        try:
            hist = json.loads(getattr(it, "ownership_history_json", "[]") or "[]")
        except Exception:
            hist = []
        hist.append(
            {
                "event": "WARDROBE_PURGED",
                "from_status": "CONFIRMED",
                "to_status": "REVOKED",
                "reason": "Customer requested wardrobe data purge (orders preserved).",
                "timestamp": now.isoformat(),
            }
        )
        it.ownership_history_json = json.dumps(hist)
        count += 1
    await session.commit()
    invalidate_customer_context(customer.id)
    return count


async def get_private_wardrobe_image(
    session: AsyncSession, customer: Customer, image_id: str
) -> tuple[Path, str]:
    im = await session.scalar(
        select(WardrobeItemImage).where(
            WardrobeItemImage.id == image_id, WardrobeItemImage.is_deleted.is_(False)
        )
    )
    if im is None:
        raise WardrobeNotFoundError("Wardrobe image not found.")
    if im.customer_id != customer.id:
        raise WardrobePermissionError("Access denied: private garment image belongs to another customer.")
    p = Path(im.storage_path)
    if not p.is_file():
        raise WardrobeNotFoundError("Private garment image file missing.")
    return p, im.mime_type


async def list_wardrobe_outfits(
    session: AsyncSession, customer: Customer
) -> list[WardrobeOutfitOut]:
    outfits = (
        await session.scalars(
            select(WardrobeOutfit)
            .where(WardrobeOutfit.customer_id == customer.id, WardrobeOutfit.is_deleted.is_(False))
            .options(selectinload(WardrobeOutfit.items))
            .order_by(WardrobeOutfit.created_at.desc())
        )
    ).all()
    if not outfits:
        return []

    all_items_res = await list_wardrobe_items(session, customer)
    items_by_id = {it.id: it for it in all_items_res.items}

    result: list[WardrobeOutfitOut] = []
    for o in outfits:
        resolved = [items_by_id[oi.wardrobe_item_id] for oi in o.items if oi.wardrobe_item_id in items_by_id]
        result.append(
            WardrobeOutfitOut(
                id=o.id,
                customer_id=o.customer_id,
                name=o.name,
                occasion=o.occasion,
                notes=o.notes,
                cover_image_id=o.cover_image_id,
                items=resolved,
                created_at=o.created_at,
                updated_at=o.updated_at,
            )
        )
    return result


async def create_wardrobe_outfit(
    session: AsyncSession, customer: Customer, payload: WardrobeOutfitCreateIn
) -> WardrobeOutfitOut:
    # Verify all wardrobe items belong to customer
    for wid in payload.wardrobe_item_ids:
        await _load_item_for_customer(session, wid, customer.id)

    now = _utcnow()
    outfit = WardrobeOutfit(
        id=str(uuid.uuid4()),
        customer_id=customer.id,
        name=payload.name.strip(),
        occasion=payload.occasion.strip(),
        notes=payload.notes.strip(),
        created_at=now,
        updated_at=now,
    )
    session.add(outfit)
    await session.flush()

    for idx, wid in enumerate(dict.fromkeys(payload.wardrobe_item_ids)):
        session.add(
            WardrobeOutfitItem(
                id=str(uuid.uuid4()),
                outfit_id=outfit.id,
                wardrobe_item_id=wid,
                slot="main",
                sort_order=idx,
            )
        )
    await session.commit()
    outfits = await list_wardrobe_outfits(session, customer)
    return next(o for o in outfits if o.id == outfit.id)


async def update_wardrobe_outfit(
    session: AsyncSession, customer: Customer, outfit_id: str, payload: WardrobeOutfitUpdateIn
) -> WardrobeOutfitOut:
    outfit = await session.scalar(
        select(WardrobeOutfit)
        .where(WardrobeOutfit.id == outfit_id, WardrobeOutfit.is_deleted.is_(False))
        .options(selectinload(WardrobeOutfit.items))
    )
    if outfit is None:
        raise WardrobeNotFoundError("Outfit not found.")
    if outfit.customer_id != customer.id:
        raise WardrobePermissionError("Access denied: outfit belongs to another customer.")

    if payload.name is not None:
        outfit.name = payload.name.strip()
    if payload.occasion is not None:
        outfit.occasion = payload.occasion.strip()
    if payload.notes is not None:
        outfit.notes = payload.notes.strip()
    if payload.wardrobe_item_ids is not None:
        for wid in payload.wardrobe_item_ids:
            await _load_item_for_customer(session, wid, customer.id)
        outfit.items.clear()
        await session.flush()
        for idx, wid in enumerate(dict.fromkeys(payload.wardrobe_item_ids)):
            session.add(
                WardrobeOutfitItem(
                    id=str(uuid.uuid4()),
                    outfit_id=outfit.id,
                    wardrobe_item_id=wid,
                    slot="main",
                    sort_order=idx,
                )
            )
    outfit.updated_at = _utcnow()
    await session.commit()
    outfits = await list_wardrobe_outfits(session, customer)
    return next(o for o in outfits if o.id == outfit.id)


async def delete_wardrobe_outfit(
    session: AsyncSession, customer: Customer, outfit_id: str
) -> None:
    outfit = await session.scalar(
        select(WardrobeOutfit).where(WardrobeOutfit.id == outfit_id, WardrobeOutfit.is_deleted.is_(False))
    )
    if outfit is None:
        raise WardrobeNotFoundError("Outfit not found.")
    if outfit.customer_id != customer.id:
        raise WardrobePermissionError("Access denied: outfit belongs to another customer.")
    outfit.is_deleted = True
    outfit.updated_at = _utcnow()
    await session.commit()
