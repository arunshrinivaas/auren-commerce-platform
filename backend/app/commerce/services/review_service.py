"""Customer ratings, reviews, eligibility, media sanitization, and moderation services."""

from __future__ import annotations

import hashlib
import json
import struct
import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Customer,
    Order,
    OrderItem,
    Product,
    ProductReview,
    ProductVariant,
    ReviewAttribute,
    ReviewAuditLog,
    ReviewEligibility,
    ReviewMedia,
    ReviewReport,
    ReviewResponse,
    ReviewVote,
)
from app.commerce.schemas.reviews import (
    AttributeAveragesOut,
    FitBreakdownOut,
    ProductReviewOut,
    ProductReviewSummaryOut,
    ReviewAttributesOut,
    ReviewCreateIn,
    ReviewMediaModerationIn,
    ReviewMediaOut,
    ReviewModerationIn,
    ReviewReportIn,
    ReviewResponseIn,
    ReviewResponseOut,
    ReviewUpdateIn,
    ViewerEligibilityOut,
)
from app.core.config import get_settings

UPLOAD_DIR = Path(__file__).resolve().parents[3] / "uploads" / "review_media"
MAX_MEDIA_BYTES = 5 * 1024 * 1024
MIN_DIM = 100
MAX_DIM = 4096
MAX_MEDIA_PER_REVIEW = 4

# Simple per-process sliding-window rate limiter
_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)


class ReviewError(Exception):
    """Base review domain error."""


class ReviewNotFoundError(ReviewError):
    """Raised when a product or review resource does not exist."""


class ReviewForbiddenError(ReviewError):
    """Raised when customer is ineligible or not the owner."""


class ReviewConflictError(ReviewError):
    """Raised on duplicate review or invalid state."""


class ReviewRateLimitError(ReviewError):
    """Raised when review endpoint rate limit is exceeded."""


def check_rate_limit(key: str, *, max_requests: int = 10, window_seconds: int = 60) -> None:
    now = time.monotonic()
    bucket = [t for t in _RATE_BUCKETS[key] if now - t < window_seconds]
    if len(bucket) >= max_requests:
        _RATE_BUCKETS[key] = bucket
        raise ReviewRateLimitError("Too many requests. Please wait before trying again.")
    bucket.append(now)
    _RATE_BUCKETS[key] = bucket


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _author_display_name(first_name: str, last_name: str) -> str:
    first = first_name.strip()
    last = last_name.strip()
    if not first and not last:
        return "AUREN Client"
    if not last:
        return first
    return f"{first} {last[0]}."


def _extract_ai_prep_tags(body: str, rating: int, fit_feedback: str | None) -> tuple[list[str], list[str], list[str]]:
    """Deterministic keyword theme extraction for future AI analysis (never alters review text)."""
    lower = body.lower()
    positive: list[str] = []
    complaints: list[str] = []
    flags: list[str] = []

    if any(k in lower for k in ("fabric", "wool", "cotton", "merino", "soft", "drape", "texture")):
        if rating >= 4:
            positive.append("fabric_quality")
        elif rating <= 2:
            complaints.append("fabric_concern")
    if any(k in lower for k in ("stitch", "seam", "tailor", "construction", "finish")):
        if rating >= 4:
            positive.append("construction_finish")
        elif rating <= 2:
            complaints.append("construction_defect")
            flags.append("quality_inspection")
    if any(k in lower for k in ("shrink", "pill", "tear", "loose", "defect", "broken")):
        complaints.append("durability_issue")
        flags.append("quality_inspection")
    if fit_feedback == "RUNS_SMALL":
        complaints.append("sizing_runs_small")
    elif fit_feedback == "RUNS_LARGE":
        complaints.append("sizing_runs_large")
    elif fit_feedback == "TRUE_TO_SIZE":
        positive.append("true_to_size_fit")
    if any(k in lower for k in ("comfort", "breathable", "lightweight")):
        positive.append("comfort")
    return sorted(set(positive)), sorted(set(complaints)), sorted(set(flags))


def _sanitize_and_inspect_image(raw: bytes, declared_mime: str) -> tuple[bytes, str, int, int]:
    """Validate magic bytes, dimensions, and strip EXIF/metadata chunks from JPEG/PNG."""
    if len(raw) == 0 or len(raw) > MAX_MEDIA_BYTES:
        raise ReviewError("Image must be non-empty and at most 5 MB.")

    # JPEG check
    if raw[:3] == b"\xff\xd8\xff":
        if declared_mime and declared_mime not in ("image/jpeg", "image/jpg"):
            raise ReviewError("MIME type does not match JPEG file signature.")
        out = bytearray(b"\xff\xd8")
        idx = 2
        width = height = 0
        while idx < len(raw) - 1:
            if raw[idx] != 0xFF:
                raise ReviewError("Corrupt JPEG stream.")
            marker = raw[idx + 1]
            if marker == 0xD9:  # EOI
                out.extend(b"\xff\xd9")
                break
            if marker == 0xDA:  # SOS -> copy rest of entropy-coded stream
                out.extend(raw[idx:])
                break
            if idx + 4 > len(raw):
                raise ReviewError("Truncated JPEG segment.")
            seg_len = struct.unpack(">H", raw[idx + 2 : idx + 4])[0]
            seg_end = idx + 2 + seg_len
            if seg_end > len(raw) or seg_len < 2:
                raise ReviewError("Invalid JPEG segment length.")
            if marker in (0xC0, 0xC1, 0xC2) and seg_len >= 7:
                height, width = struct.unpack(">HH", raw[idx + 5 : idx + 9])
            # Strip APP1..APP13 (EXIF, XMP, IPTC) and COM segments
            if not (0xE1 <= marker <= 0xED or marker == 0xFE):
                out.extend(raw[idx:seg_end])
            idx = seg_end
        if not (MIN_DIM <= width <= MAX_DIM and MIN_DIM <= height <= MAX_DIM):
            raise ReviewError(f"Image dimensions must be between {MIN_DIM}px and {MAX_DIM}px.")
        return bytes(out), "image/jpeg", width, height

    # PNG check
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        if declared_mime and declared_mime != "image/png":
            raise ReviewError("MIME type does not match PNG file signature.")
        if len(raw) < 33:
            raise ReviewError("Truncated PNG file.")
        out = bytearray(raw[:8])
        idx = 8
        width = height = 0
        while idx + 8 <= len(raw):
            chunk_len = struct.unpack(">I", raw[idx : idx + 4])[0]
            chunk_type = raw[idx + 4 : idx + 8]
            chunk_end = idx + 12 + chunk_len
            if chunk_end > len(raw):
                raise ReviewError("Truncated PNG chunk.")
            if chunk_type == b"IHDR" and chunk_len >= 8:
                width, height = struct.unpack(">II", raw[idx + 8 : idx + 16])
            # Strip metadata chunks (tEXt, zTXt, iTXt, eXIf, tIME)
            if chunk_type not in (b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"):
                out.extend(raw[idx:chunk_end])
            idx = chunk_end
            if chunk_type == b"IEND":
                break
        if not (MIN_DIM <= width <= MAX_DIM and MIN_DIM <= height <= MAX_DIM):
            raise ReviewError(f"Image dimensions must be between {MIN_DIM}px and {MAX_DIM}px.")
        return bytes(out), "image/png", width, height

    raise ReviewError("Unsupported image format. Only JPEG and PNG are permitted.")


async def _sync_eligibility(
    session: AsyncSession, customer_id: str, product_id: str
) -> list[ReviewEligibility]:
    """Ensure completed/paid orders for (customer_id, product_id) have review_eligibility rows."""
    stmt = (
        select(OrderItem, Order)
        .join(Order, OrderItem.order_id == Order.id)
        .outerjoin(ProductVariant, OrderItem.variant_id == ProductVariant.id)
        .where(
            Order.customer_id == customer_id,
            Order.payment_status.in_(("PAID", "SIMULATED_PAID")),
            ProductVariant.product_id == product_id,
        )
    )
    rows = (await session.execute(stmt)).all()
    for oi, order in rows:
        existing = await session.scalar(
            select(ReviewEligibility).where(ReviewEligibility.order_item_id == oi.id)
        )
        if existing is None:
            session.add(
                ReviewEligibility(
                    customer_id=customer_id,
                    product_id=product_id,
                    order_id=order.id,
                    order_item_id=oi.id,
                    is_eligible=True,
                    has_reviewed=False,
                    eligible_at=order.created_at,
                )
            )
    await session.flush()
    elig_rows = (
        await session.scalars(
            select(ReviewEligibility)
            .where(
                ReviewEligibility.customer_id == customer_id,
                ReviewEligibility.product_id == product_id,
                ReviewEligibility.is_eligible.is_(True),
            )
            .order_by(ReviewEligibility.eligible_at.asc())
        )
    ).all()
    return list(elig_rows)


def _serialize_review(
    review: ProductReview,
    author_name: str,
    *,
    viewer_id: str | None = None,
    viewer_is_mod: bool = False,
    voted_ids: set[str] | None = None,
) -> ProductReviewOut:
    is_owner = viewer_id is not None and review.customer_id == viewer_id
    visible_media = [
        ReviewMediaOut(
            id=m.id,
            url=f"/api/v1/review-media/{m.id}/file",
            mime_type=m.mime_type,
            width=m.width,
            height=m.height,
            moderation_status=m.moderation_status,
            exif_stripped=m.exif_stripped,
        )
        for m in review.media
        if m.moderation_status == "APPROVED" or is_owner or viewer_is_mod
    ]
    attrs_out = None
    if review.attributes is not None:
        attrs_out = ReviewAttributesOut(
            quality_rating=review.attributes.quality_rating,
            fit_rating=review.attributes.fit_rating,
            comfort_rating=review.attributes.comfort_rating,
            value_rating=review.attributes.value_rating,
            category_ratings=json.loads(review.attributes.category_ratings_json or "{}"),
            positive_themes=json.loads(review.attributes.positive_themes_json or "[]"),
            complaint_themes=json.loads(review.attributes.complaint_themes_json or "[]"),
            quality_flags=json.loads(review.attributes.quality_flags_json or "[]"),
        )
    resp_out = None
    if review.response is not None:
        resp_out = ReviewResponseOut(
            id=review.response.id,
            body=review.response.body,
            created_at=review.response.created_at,
            updated_at=review.response.updated_at,
        )
    origin = "SYNTHETIC_DEMO" if (review.review_origin == "SYNTHETIC_DEMO" or review.is_demo) else "CUSTOMER"
    is_demo_flag = origin == "SYNTHETIC_DEMO"
    display_author = (
        review.reviewer_display_name.strip()
        if (is_demo_flag and review.reviewer_display_name)
        else author_name
    )
    return ProductReviewOut(
        id=review.id,
        product_id=review.product_id,
        customer_id=review.customer_id,
        author_name=display_author,
        rating=review.rating,
        title=review.title,
        body=review.body,
        fit_feedback=review.fit_feedback,
        verified_purchase=False if is_demo_flag else review.verified_purchase,
        status=review.status,
        review_origin=origin,
        is_demo=is_demo_flag,
        helpful_count=review.helpful_count,
        viewer_has_voted=(review.id in (voted_ids or set())),
        is_owner=is_owner,
        attributes=attrs_out,
        media=visible_media,
        auren_response=resp_out,
        edited_at=review.edited_at,
        created_at=review.created_at,
    )


async def list_product_reviews(
    session: AsyncSession,
    slug: str,
    *,
    sort: str = "recent",
    verified_only: bool = False,
    rating: int | None = None,
    fit_feedback: str | None = None,
    page: int = 1,
    page_size: int = 10,
    viewer: Customer | None = None,
) -> ProductReviewSummaryOut:
    product = await session.scalar(
        select(Product).where(Product.slug == slug, Product.is_active.is_(True))
    )
    if product is None or product.approval_status not in ("APPROVED", "COMING_SOON"):
        raise ReviewNotFoundError(f"Product '{slug}' not found.")

    settings = get_settings()
    demo_enabled = bool(
        settings.enable_demo_reviews and settings.environment.lower() != "production"
    )
    empty_dist = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
    if product.approval_status == "COMING_SOON" and not demo_enabled:
        return ProductReviewSummaryOut(
            product_slug=slug,
            is_coming_soon=True,
            average_rating=None,
            total_reviews=0,
            genuine_review_average=None,
            genuine_review_count=0,
            demo_review_average=None,
            demo_review_count=0,
            demo_reviews_enabled=False,
            distribution=empty_dist,
            attribute_averages=AttributeAveragesOut(),
            category_attribute_averages={},
            fit_breakdown=FitBreakdownOut(),
            viewer_eligibility=ViewerEligibilityOut(
                can_review=False,
                has_reviewed=False,
                reason="Reviews are not yet available for currently unavailable products.",
            )
            if viewer
            else None,
            reviews=[],
            page=1,
            page_size=page_size,
            total_pages=1,
        )

    base_filters = [
        ProductReview.product_id == product.id,
        ProductReview.status == "PUBLISHED",
    ]
    if not demo_enabled:
        base_filters.append(ProductReview.review_origin == "CUSTOMER")
        base_filters.append(ProductReview.is_demo.is_(False))

    # Aggregate over all published reviews (unfiltered), keeping genuine & demo strictly separated
    all_rows = (
        await session.scalars(
            select(ProductReview)
            .where(*base_filters)
            .options(selectinload(ProductReview.attributes))
        )
    ).all()

    genuine_rows = [
        r for r in all_rows if r.review_origin == "CUSTOMER" and not r.is_demo
    ]
    demo_rows = (
        [r for r in all_rows if (r.review_origin == "SYNTHETIC_DEMO" or r.is_demo)]
        if demo_enabled
        else []
    )

    genuine_count = len(genuine_rows)
    genuine_avg = (
        round(sum(r.rating for r in genuine_rows) / genuine_count, 2)
        if genuine_count > 0
        else None
    )
    demo_count = len(demo_rows)
    demo_avg = (
        round(sum(r.rating for r in demo_rows) / demo_count, 2)
        if demo_count > 0
        else None
    )

    # Never mix genuine and synthetic reviews in the same aggregate or list
    showing_demo_only = genuine_count == 0 and demo_count > 0 and demo_enabled
    active_rows = demo_rows if showing_demo_only else genuine_rows

    dist = dict(empty_dist)
    fit_counts = {"RUNS_SMALL": 0, "TRUE_TO_SIZE": 0, "RUNS_LARGE": 0}
    q_vals, f_vals, c_vals, v_vals = [], [], [], []
    cat_buckets: dict[str, list[int]] = defaultdict(list)

    for rev in active_rows:
        dist[rev.rating] = dist.get(rev.rating, 0) + 1
        if rev.fit_feedback in fit_counts:
            fit_counts[rev.fit_feedback] += 1
        if rev.attributes:
            if rev.attributes.quality_rating is not None:
                q_vals.append(rev.attributes.quality_rating)
            if rev.attributes.fit_rating is not None:
                f_vals.append(rev.attributes.fit_rating)
            if rev.attributes.comfort_rating is not None:
                c_vals.append(rev.attributes.comfort_rating)
            if rev.attributes.value_rating is not None:
                v_vals.append(rev.attributes.value_rating)
            cat_map = json.loads(rev.attributes.category_ratings_json or "{}")
            if isinstance(cat_map, dict):
                for attr_k, attr_v in cat_map.items():
                    if isinstance(attr_v, (int, float)):
                        cat_buckets[str(attr_k)].append(int(attr_v))

    avg_rating = genuine_avg
    total_reviews = genuine_count
    attr_avgs = AttributeAveragesOut(
        quality=round(sum(q_vals) / len(q_vals), 2) if q_vals else None,
        fit=round(sum(f_vals) / len(f_vals), 2) if f_vals else None,
        comfort=round(sum(c_vals) / len(c_vals), 2) if c_vals else None,
        value=round(sum(v_vals) / len(v_vals), 2) if v_vals else None,
    )
    cat_attr_avgs = {
        k: round(sum(vals) / len(vals), 2)
        for k, vals in cat_buckets.items()
        if vals
    }

    # Filtered list query (strictly scoped to either genuine or demo, never mixed)
    list_filters = list(base_filters)
    if showing_demo_only:
        list_filters.append(ProductReview.review_origin == "SYNTHETIC_DEMO")
    else:
        list_filters.append(ProductReview.review_origin == "CUSTOMER")
        list_filters.append(ProductReview.is_demo.is_(False))
    if verified_only:
        list_filters.append(ProductReview.verified_purchase.is_(True))
    if rating is not None:
        list_filters.append(ProductReview.rating == rating)
    if fit_feedback is not None:
        list_filters.append(ProductReview.fit_feedback == fit_feedback)

    stmt = (
        select(ProductReview, Customer.first_name, Customer.last_name)
        .join(Customer, ProductReview.customer_id == Customer.id)
        .where(*list_filters)
        .options(
            selectinload(ProductReview.attributes),
            selectinload(ProductReview.media),
            selectinload(ProductReview.response),
        )
    )
    if sort == "highest":
        stmt = stmt.order_by(ProductReview.rating.desc(), ProductReview.created_at.desc())
    elif sort == "lowest":
        stmt = stmt.order_by(ProductReview.rating.asc(), ProductReview.created_at.desc())
    elif sort == "helpful":
        stmt = stmt.order_by(ProductReview.helpful_count.desc(), ProductReview.created_at.desc())
    else:
        stmt = stmt.order_by(ProductReview.created_at.desc())

    filtered_total = int(
        (await session.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
    )
    total_pages = max(1, (filtered_total + page_size - 1) // page_size) if filtered_total > 0 else 1
    rows = (await session.execute(stmt.offset((page - 1) * page_size).limit(page_size))).all()

    voted_ids: set[str] = set()
    viewer_elig: ViewerEligibilityOut | None = None
    viewer_is_mod = bool(viewer and viewer.role in ("ADMIN", "CURATOR"))

    if viewer is not None:
        review_ids = [r.id for r, _, _ in rows]
        if review_ids:
            votes = (
                await session.scalars(
                    select(ReviewVote.review_id).where(
                        ReviewVote.customer_id == viewer.id,
                        ReviewVote.review_id.in_(review_ids),
                    )
                )
            ).all()
            voted_ids = set(votes)

        if product.approval_status == "COMING_SOON":
            viewer_elig = ViewerEligibilityOut(
                can_review=False,
                has_reviewed=False,
                reason="Reviews are not yet available for currently unavailable products.",
            )
        else:
            elig_rows = await _sync_eligibility(session, viewer.id, product.id)
            await session.commit()
            unreviewed = [e for e in elig_rows if not e.has_reviewed]
            if unreviewed:
                viewer_elig = ViewerEligibilityOut(
                    can_review=True,
                    has_reviewed=len(elig_rows) > len(unreviewed),
                    reason="Verified purchase eligible for review.",
                )
            elif elig_rows:
                viewer_elig = ViewerEligibilityOut(
                    can_review=False,
                    has_reviewed=True,
                    reason="You have already reviewed all eligible purchases of this item.",
                )
            else:
                viewer_elig = ViewerEligibilityOut(
                    can_review=False,
                    has_reviewed=False,
                    reason="Only customers with a completed purchase of this item may submit a review.",
                )

    serialized = [
        _serialize_review(
            rev,
            _author_display_name(first_name, last_name),
            viewer_id=viewer.id if viewer else None,
            viewer_is_mod=viewer_is_mod,
            voted_ids=voted_ids,
        )
        for rev, first_name, last_name in rows
    ]

    return ProductReviewSummaryOut(
        product_slug=slug,
        is_coming_soon=(product.approval_status == "COMING_SOON"),
        average_rating=avg_rating,
        total_reviews=total_reviews,
        genuine_review_average=genuine_avg,
        genuine_review_count=genuine_count,
        demo_review_average=demo_avg,
        demo_review_count=demo_count,
        demo_reviews_enabled=demo_enabled,
        distribution=dist,
        attribute_averages=attr_avgs,
        category_attribute_averages=cat_attr_avgs,
        fit_breakdown=FitBreakdownOut(**fit_counts),
        viewer_eligibility=viewer_elig,
        reviews=serialized,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


async def create_product_review(
    session: AsyncSession,
    slug: str,
    customer: Customer,
    payload: ReviewCreateIn,
) -> ProductReviewOut:
    check_rate_limit(f"review_create:{customer.id}", max_requests=10, window_seconds=60)

    product = await session.scalar(
        select(Product).where(Product.slug == slug, Product.is_active.is_(True))
    )
    if product is None:
        raise ReviewNotFoundError(f"Product '{slug}' not found.")
    if product.approval_status != "APPROVED":
        raise ReviewForbiddenError("Reviews are only permitted for approved, purchasable products.")

    elig_rows = await _sync_eligibility(session, customer.id, product.id)
    if not elig_rows:
        raise ReviewForbiddenError(
            "Only customers with a completed purchase of this product can submit a review."
        )

    unreviewed = [e for e in elig_rows if not e.has_reviewed]
    if not unreviewed:
        raise ReviewConflictError(
            "Duplicate review rejected: you have already reviewed this purchase."
        )
    target_elig = unreviewed[0]

    pos_themes, comp_themes, q_flags = _extract_ai_prep_tags(
        payload.body, payload.rating, payload.fit_feedback
    )
    review = ProductReview(
        product_id=product.id,
        customer_id=customer.id,
        order_item_id=target_elig.order_item_id,
        rating=payload.rating,
        title=payload.title.strip(),
        body=payload.body.strip(),
        fit_feedback=payload.fit_feedback,
        verified_purchase=True,
        status="PUBLISHED",
        review_origin="CUSTOMER",
        is_demo=False,
    )
    session.add(review)
    await session.flush()

    attrs = payload.attributes
    session.add(
        ReviewAttribute(
            review_id=review.id,
            quality_rating=attrs.quality_rating if attrs else None,
            fit_rating=attrs.fit_rating if attrs else None,
            comfort_rating=attrs.comfort_rating if attrs else None,
            value_rating=attrs.value_rating if attrs else None,
            positive_themes_json=json.dumps(pos_themes),
            complaint_themes_json=json.dumps(comp_themes),
            quality_flags_json=json.dumps(q_flags),
        )
    )

    target_elig.has_reviewed = True
    target_elig.reviewed_at = _utcnow()

    session.add(
        ReviewAuditLog(
            review_id=review.id,
            actor_id=customer.id,
            actor_role=customer.role,
            action="CREATE_REVIEW",
            previous_status=None,
            new_status="PUBLISHED",
            notes=f"Verified order_item={target_elig.order_item_id}",
        )
    )
    await session.commit()

    loaded = await session.scalar(
        select(ProductReview)
        .where(ProductReview.id == review.id)
        .options(
            selectinload(ProductReview.attributes),
            selectinload(ProductReview.media),
            selectinload(ProductReview.response),
        )
    )
    assert loaded is not None
    return _serialize_review(
        loaded,
        _author_display_name(customer.first_name, customer.last_name),
        viewer_id=customer.id,
    )


async def update_product_review(
    session: AsyncSession,
    review_id: str,
    customer: Customer,
    payload: ReviewUpdateIn,
) -> ProductReviewOut:
    review = await session.scalar(
        select(ProductReview)
        .where(ProductReview.id == review_id)
        .options(
            selectinload(ProductReview.attributes),
            selectinload(ProductReview.media),
            selectinload(ProductReview.response),
        )
    )
    if review is None:
        raise ReviewNotFoundError("Review not found.")
    if review.customer_id != customer.id:
        raise ReviewForbiddenError("You may only edit your own reviews.")
    if review.status == "REJECTED":
        raise ReviewConflictError("Rejected reviews cannot be edited.")

    if payload.rating is not None:
        review.rating = payload.rating
    if payload.title is not None:
        review.title = payload.title.strip()
    if payload.body is not None:
        review.body = payload.body.strip()
    if payload.fit_feedback is not None:
        review.fit_feedback = payload.fit_feedback
    review.edited_at = _utcnow()

    pos_themes, comp_themes, q_flags = _extract_ai_prep_tags(
        review.body, review.rating, review.fit_feedback
    )
    if review.attributes is None:
        review.attributes = ReviewAttribute(review_id=review.id)
    if payload.attributes is not None:
        if payload.attributes.quality_rating is not None:
            review.attributes.quality_rating = payload.attributes.quality_rating
        if payload.attributes.fit_rating is not None:
            review.attributes.fit_rating = payload.attributes.fit_rating
        if payload.attributes.comfort_rating is not None:
            review.attributes.comfort_rating = payload.attributes.comfort_rating
        if payload.attributes.value_rating is not None:
            review.attributes.value_rating = payload.attributes.value_rating
    review.attributes.positive_themes_json = json.dumps(pos_themes)
    review.attributes.complaint_themes_json = json.dumps(comp_themes)
    review.attributes.quality_flags_json = json.dumps(q_flags)

    session.add(
        ReviewAuditLog(
            review_id=review.id,
            actor_id=customer.id,
            actor_role=customer.role,
            action="EDIT_REVIEW",
            previous_status=review.status,
            new_status=review.status,
            notes="Customer edited review",
        )
    )
    await session.commit()
    await session.refresh(review)
    return _serialize_review(
        review,
        _author_display_name(customer.first_name, customer.last_name),
        viewer_id=customer.id,
    )


async def upload_review_media(
    session: AsyncSession,
    review_id: str,
    customer: Customer,
    raw_bytes: bytes,
    declared_mime: str,
) -> ReviewMediaOut:
    check_rate_limit(f"review_media:{customer.id}", max_requests=10, window_seconds=60)

    review = await session.scalar(
        select(ProductReview)
        .where(ProductReview.id == review_id)
        .options(selectinload(ProductReview.media))
    )
    if review is None:
        raise ReviewNotFoundError("Review not found.")
    if review.customer_id != customer.id:
        raise ReviewForbiddenError("You may only upload photos to your own review.")
    if len(review.media) >= MAX_MEDIA_PER_REVIEW:
        raise ReviewConflictError(f"Maximum {MAX_MEDIA_PER_REVIEW} photos allowed per review.")

    sanitized_bytes, safe_mime, width, height = _sanitize_and_inspect_image(raw_bytes, declared_mime)
    ext = "jpg" if safe_mime == "image/jpeg" else "png"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4()}.{ext}"
    dest = UPLOAD_DIR / filename
    dest.write_bytes(sanitized_bytes)

    digest = hashlib.sha256(sanitized_bytes).hexdigest()
    media = ReviewMedia(
        review_id=review.id,
        storage_path=f"review_media/{filename}",
        mime_type=safe_mime,
        file_size_bytes=len(sanitized_bytes),
        width=width,
        height=height,
        sha256_hex=digest,
        moderation_status="PENDING_REVIEW",
        exif_stripped=True,
    )
    session.add(media)
    await session.flush()

    session.add(
        ReviewAuditLog(
            review_id=review.id,
            actor_id=customer.id,
            actor_role=customer.role,
            action="UPLOAD_MEDIA",
            previous_status=None,
            new_status="PENDING_REVIEW",
            notes=f"media_id={media.id}",
        )
    )
    await session.commit()
    return ReviewMediaOut(
        id=media.id,
        url=f"/api/v1/review-media/{media.id}/file",
        mime_type=media.mime_type,
        width=media.width,
        height=media.height,
        moderation_status=media.moderation_status,
        exif_stripped=media.exif_stripped,
    )


async def toggle_helpful_vote(
    session: AsyncSession, review_id: str, customer: Customer
) -> dict[str, int | bool]:
    check_rate_limit(f"review_vote:{customer.id}", max_requests=30, window_seconds=60)
    review = await session.scalar(select(ProductReview).where(ProductReview.id == review_id))
    if review is None or review.status != "PUBLISHED":
        raise ReviewNotFoundError("Review not found.")
    if review.review_origin == "SYNTHETIC_DEMO" or review.is_demo:
        raise ReviewForbiddenError("Helpful votes are disabled for synthetic demo reviews.")

    existing = await session.scalar(
        select(ReviewVote).where(
            ReviewVote.review_id == review_id, ReviewVote.customer_id == customer.id
        )
    )
    if existing is None:
        session.add(ReviewVote(review_id=review_id, customer_id=customer.id, vote_type="HELPFUL"))
        review.helpful_count += 1
        await session.commit()
    return {"helpful_count": review.helpful_count, "voted": True}


async def report_review(
    session: AsyncSession, review_id: str, customer: Customer, payload: ReviewReportIn
) -> dict[str, str]:
    check_rate_limit(f"review_report:{customer.id}", max_requests=10, window_seconds=60)
    review = await session.scalar(select(ProductReview).where(ProductReview.id == review_id))
    if review is None:
        raise ReviewNotFoundError("Review not found.")
    if review.review_origin == "SYNTHETIC_DEMO" or review.is_demo:
        raise ReviewForbiddenError("Reporting is disabled for synthetic demo reviews.")

    existing = await session.scalar(
        select(ReviewReport).where(
            ReviewReport.review_id == review_id, ReviewReport.reporter_customer_id == customer.id
        )
    )
    if existing is not None:
        raise ReviewConflictError("You have already reported this review.")

    session.add(
        ReviewReport(
            review_id=review_id,
            reporter_customer_id=customer.id,
            reason=payload.reason,
            details=payload.details.strip(),
            status="OPEN",
        )
    )
    review.report_count += 1
    session.add(
        ReviewAuditLog(
            review_id=review.id,
            actor_id=customer.id,
            actor_role=customer.role,
            action="REPORT_REVIEW",
            previous_status=review.status,
            new_status=review.status,
            notes=payload.reason,
        )
    )
    await session.commit()
    return {"status": "OPEN"}


async def upsert_review_response(
    session: AsyncSession, review_id: str, moderator: Customer, payload: ReviewResponseIn
) -> ReviewResponseOut:
    review = await session.scalar(
        select(ProductReview)
        .where(ProductReview.id == review_id)
        .options(selectinload(ProductReview.response))
    )
    if review is None:
        raise ReviewNotFoundError("Review not found.")
    if review.review_origin == "SYNTHETIC_DEMO" or review.is_demo:
        raise ReviewForbiddenError("Staff responses are disabled for synthetic demo reviews.")

    if review.response is None:
        resp = ReviewResponse(
            review_id=review.id,
            responder_customer_id=moderator.id,
            body=payload.body.strip(),
        )
        session.add(resp)
        await session.flush()
    else:
        resp = review.response
        resp.responder_customer_id = moderator.id
        resp.body = payload.body.strip()

    session.add(
        ReviewAuditLog(
            review_id=review.id,
            actor_id=moderator.id,
            actor_role=moderator.role,
            action="AUREN_RESPONSE",
            previous_status=review.status,
            new_status=review.status,
            notes="Official AUREN response published",
        )
    )
    await session.commit()
    await session.refresh(resp)
    return ReviewResponseOut(
        id=resp.id,
        body=resp.body,
        created_at=resp.created_at,
        updated_at=resp.updated_at,
    )


async def moderate_review(
    session: AsyncSession, review_id: str, moderator: Customer, payload: ReviewModerationIn
) -> dict[str, str]:
    review = await session.scalar(select(ProductReview).where(ProductReview.id == review_id))
    if review is None:
        raise ReviewNotFoundError("Review not found.")
    if review.review_origin == "SYNTHETIC_DEMO" or review.is_demo:
        raise ReviewForbiddenError("Reporting is disabled for synthetic demo reviews.")
    prev = review.status
    review.status = payload.status
    session.add(
        ReviewAuditLog(
            review_id=review.id,
            actor_id=moderator.id,
            actor_role=moderator.role,
            action="MODERATE_REVIEW",
            previous_status=prev,
            new_status=payload.status,
            notes=payload.notes.strip(),
        )
    )
    await session.commit()
    return {"review_id": review.id, "status": review.status}


async def moderate_review_media(
    session: AsyncSession, media_id: str, moderator: Customer, payload: ReviewMediaModerationIn
) -> dict[str, str]:
    media = await session.scalar(select(ReviewMedia).where(ReviewMedia.id == media_id))
    if media is None:
        raise ReviewNotFoundError("Review media not found.")
    prev = media.moderation_status
    media.moderation_status = payload.moderation_status
    session.add(
        ReviewAuditLog(
            review_id=media.review_id,
            actor_id=moderator.id,
            actor_role=moderator.role,
            action="MODERATE_MEDIA",
            previous_status=prev,
            new_status=payload.moderation_status,
            notes=f"media_id={media.id}; {payload.notes.strip()}",
        )
    )
    await session.commit()
    return {"media_id": media.id, "moderation_status": media.moderation_status}


async def get_review_media_file(
    session: AsyncSession, media_id: str, viewer: Customer | None
) -> tuple[Path, str]:
    media = await session.scalar(
        select(ReviewMedia)
        .where(ReviewMedia.id == media_id)
        .options(selectinload(ReviewMedia.review))
    )
    if media is None:
        raise ReviewNotFoundError("Review media not found.")
    is_owner = viewer is not None and media.review.customer_id == viewer.id
    is_mod = viewer is not None and viewer.role in ("ADMIN", "CURATOR")
    if media.moderation_status != "APPROVED" and not (is_owner or is_mod):
        raise ReviewForbiddenError("Media is pending moderation.")
    file_path = UPLOAD_DIR.parent / media.storage_path
    if not file_path.exists():
        raise ReviewNotFoundError("Media file missing on disk.")
    return file_path, media.mime_type
