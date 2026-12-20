"""Deterministic product similarity detection and human curation approval workflow."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Category,
    Department,
    Product,
    ProductCurationProfile,
)
from app.commerce.schemas.curation import (
    CurationProductCreateIn,
    ProductReviewIn,
    ProductReviewOut,
    SimilarityCheckIn,
    SimilarityMatchOut,
    SimilarityReportOut,
)
from app.core.config import get_settings


class CurationError(ValueError):
    """Raised when a curation operation references missing or invalid entities."""


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 1}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


async def check_product_similarity(
    session: AsyncSession,
    payload: SimilarityCheckIn,
    *,
    threshold_override: float | None = None,
) -> SimilarityReportOut:
    """Compute deterministic similarity against active/approved products in the department."""
    threshold = (
        threshold_override
        if threshold_override is not None
        else get_settings().curation_similarity_threshold
    )
    dept = await session.scalar(
        select(Department).where(Department.slug == payload.department_slug)
    )
    if dept is None:
        raise CurationError(f"Unknown department '{payload.department_slug}'.")

    candidates = (
        await session.scalars(
            select(Product)
            .where(
                Product.department_id == dept.id,
                Product.is_active.is_(True),
            )
            .options(selectinload(Product.curation_profile))
        )
    ).all()

    query_tokens = _tokens(f"{payload.name} {payload.design_identity_summary}")
    q_sil = payload.silhouette_code.strip().lower()
    q_mat = payload.material_fingerprint.strip().lower()
    q_fn = payload.functional_purpose.strip().lower()

    matches: list[SimilarityMatchOut] = []
    max_score = 0.0

    for prod in candidates:
        if payload.exclude_product_id and prod.id == payload.exclude_product_id:
            continue

        cp = prod.curation_profile
        cand_summary = cp.design_identity_summary if cp else prod.subtitle
        cand_tokens = _tokens(f"{prod.name} {cand_summary}")
        text_sim = _jaccard(query_tokens, cand_tokens)

        matched_dims: list[str] = []
        score = 0.40 * text_sim
        if text_sim >= 0.4:
            matched_dims.append("name_and_identity")

        if cp:
            if q_sil and cp.silhouette_code.strip().lower() == q_sil:
                score += 0.25
                matched_dims.append("silhouette_code")
            if q_mat and cp.material_fingerprint.strip().lower() == q_mat:
                score += 0.20
                matched_dims.append("material_fingerprint")
            if q_fn and cp.functional_purpose.strip().lower() == q_fn:
                score += 0.15
                matched_dims.append("functional_purpose")

        rounded = round(min(1.0, score), 4)
        if rounded > max_score:
            max_score = rounded
        if rounded >= threshold:
            matches.append(
                SimilarityMatchOut(
                    product_id=prod.id,
                    slug=prod.slug,
                    name=prod.name,
                    score=rounded,
                    matched_dimensions=matched_dims,
                )
            )

    matches.sort(key=lambda m: m.score, reverse=True)
    return SimilarityReportOut(
        similarity_score_max=round(max_score, 4),
        threshold=threshold,
        advisory_warning=max_score >= threshold,
        matches=matches,
    )


async def create_draft_product(
    session: AsyncSession,
    payload: CurationProductCreateIn,
) -> tuple[Product, SimilarityReportOut]:
    """Create a new Product strictly in DRAFT status with an advisory similarity check."""
    dept = await session.scalar(
        select(Department).where(Department.slug == payload.department_slug)
    )
    if dept is None:
        raise CurationError(f"Unknown department '{payload.department_slug}'.")

    category = await session.scalar(
        select(Category).where(Category.slug == payload.category_slug)
    )
    if category is None:
        raise CurationError(f"Unknown category '{payload.category_slug}'.")

    report = await check_product_similarity(
        session,
        SimilarityCheckIn(
            department_slug=payload.department_slug,
            name=payload.name,
            design_identity_summary=payload.design_identity_summary,
            silhouette_code=payload.silhouette_code,
            material_fingerprint=payload.material_fingerprint,
            functional_purpose=payload.functional_purpose,
        ),
    )

    product = Product(
        slug=payload.slug.strip(),
        sku_prefix=payload.sku_prefix.strip(),
        name=payload.name.strip(),
        subtitle=payload.subtitle.strip(),
        description=payload.description.strip(),
        price_paise=payload.price_paise,
        currency="INR",
        category_id=category.id,
        department_id=dept.id,
        fulfillment_mode="READY_TO_WEAR",
        required_membership_tier="STANDARD",
        approval_status="DRAFT",
        is_active=True,
    )
    session.add(product)
    await session.flush()

    curation_profile = ProductCurationProfile(
        product_id=product.id,
        design_identity_summary=payload.design_identity_summary.strip(),
        functional_purpose=payload.functional_purpose.strip(),
        construction_signature=payload.construction_signature.strip(),
        silhouette_code=payload.silhouette_code.strip(),
        material_fingerprint=payload.material_fingerprint.strip(),
        similarity_score_max=report.similarity_score_max,
        flagged_similar_product_ids_json=json.dumps([m.product_id for m in report.matches]),
        approval_status="DRAFT",
    )
    session.add(curation_profile)
    await session.commit()
    await session.refresh(product)
    return product, report


async def review_product(
    session: AsyncSession,
    *,
    product_id: str,
    reviewer_id: str,
    payload: ProductReviewIn,
) -> ProductReviewOut:
    """Approve or reject a product for public catalogue visibility."""
    product = await session.scalar(
        select(Product)
        .where(Product.id == product_id)
        .options(selectinload(Product.curation_profile))
    )
    if product is None:
        raise CurationError("Product not found.")

    now = datetime.now(timezone.utc)
    product.approval_status = payload.decision

    cp = product.curation_profile
    if cp is None:
        cp = ProductCurationProfile(product_id=product.id)
        session.add(cp)
    cp.approval_status = payload.decision
    cp.reviewer_id = reviewer_id
    cp.review_notes = payload.review_notes.strip()
    cp.reviewed_at = now

    await session.commit()
    return ProductReviewOut(
        product_id=product.id,
        slug=product.slug,
        approval_status=product.approval_status,
        reviewer_id=reviewer_id,
        reviewed_at=now,
    )
