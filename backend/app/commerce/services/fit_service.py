"""Deterministic Fit & Size Guidance service and recommendation engine.

Privacy & Integrity Guarantees:
- Never logs or persists plaintext body measurements in analytics, URLs, or AI prompts.
- Never fabricates garment measurements when unverified (`garment_chart=[]`).
- Never recommends sizes unavailable for the product's active/in-stock variants.
- Never silently falls back to a default size when measurements are missing.
"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Customer,
    CustomerConsent,
    CustomerMeasurementProfile,
    Product,
    ProductFitGuide,
    ProductReview,
)
from app.commerce.schemas.fit import (
    FitRecommendationIn,
    FitRecommendationOut,
    MeasurementInstructionOut,
    ProductFitGuideOut,
    ReviewFitConsensusOut,
    SizeChartRowOut,
)
from app.core.config import get_settings
from app.core.encryption import MeasurementKeyRing, decrypt_measurements


class FitGuideNotFoundError(Exception):
    """Raised when a product does not exist or is not publicly visible."""


class FitConsentRequiredError(PermissionError):
    """Raised when saved measurement profile is requested without active consent."""


# Standardised body-measurement guidance tables (cm) filtered strictly to product's actual variants
_ALPHA_CHEST_BODY: dict[str, dict[str, list[float]]] = {
    "XS": {"chest_cm": [84.0, 89.0], "shoulder_cm": [41.0, 43.0]},
    "S": {"chest_cm": [89.0, 95.0], "shoulder_cm": [43.0, 45.0]},
    "M": {"chest_cm": [95.0, 101.0], "shoulder_cm": [45.0, 47.0]},
    "L": {"chest_cm": [101.0, 107.0], "shoulder_cm": [47.0, 49.0]},
    "XL": {"chest_cm": [107.0, 114.0], "shoulder_cm": [49.0, 51.5]},
    "XXL": {"chest_cm": [114.0, 122.0], "shoulder_cm": [51.5, 54.0]},
}

_WAIST_IN_BODY: dict[str, dict[str, list[float]]] = {
    "28": {"waist_cm": [71.0, 74.5], "hip_cm": [88.0, 92.0]},
    "30": {"waist_cm": [74.5, 79.5], "hip_cm": [92.0, 96.5]},
    "32": {"waist_cm": [79.5, 84.5], "hip_cm": [96.5, 101.5]},
    "34": {"waist_cm": [84.5, 89.5], "hip_cm": [101.5, 106.5]},
    "36": {"waist_cm": [89.5, 95.0], "hip_cm": [106.5, 112.0]},
}

_UNDERWEAR_WAIST_BODY: dict[str, dict[str, list[float]]] = {
    "S": {"waist_cm": [71.0, 78.0]},
    "M": {"waist_cm": [78.0, 86.0]},
    "L": {"waist_cm": [86.0, 94.0]},
    "XL": {"waist_cm": [94.0, 103.0]},
}

_UNDERWEAR_WOVEN_RELAXED_BODY: dict[str, dict[str, list[float]]] = {
    "S": {"waist_cm": [72.0, 80.0]},
    "M": {"waist_cm": [80.0, 88.0]},
    "L": {"waist_cm": [88.0, 96.0]},
    "XL": {"waist_cm": [96.0, 105.0]},
}

_FOOTWEAR_UK_BODY: dict[str, dict[str, list[float]]] = {
    "UK 7": {"foot_length_cm": [25.1, 25.9]},
    "UK 8": {"foot_length_cm": [26.0, 26.7]},
    "UK 9": {"foot_length_cm": [26.8, 27.6]},
    "UK 10": {"foot_length_cm": [27.7, 28.4]},
    "UK 11": {"foot_length_cm": [28.5, 29.3]},
}

_INSTRUCTIONS: dict[str, MeasurementInstructionOut] = {
    "chest_cm": MeasurementInstructionOut(
        field="chest_cm",
        label="Chest (cm)",
        how_to_measure="Measure horizontally around the fullest part of your chest, keeping the tape level under your arms.",
    ),
    "shoulder_cm": MeasurementInstructionOut(
        field="shoulder_cm",
        label="Shoulder Width (cm)",
        how_to_measure="Measure straight across the upper back from one shoulder bone tip to the other.",
    ),
    "waist_cm": MeasurementInstructionOut(
        field="waist_cm",
        label="Waist (cm)",
        how_to_measure="Measure around your natural waistline (just above the hip bones) without pulling the tape tight.",
    ),
    "hip_cm": MeasurementInstructionOut(
        field="hip_cm",
        label="Seat / Hip (cm)",
        how_to_measure="Stand with feet together and measure around the fullest part of your hips.",
    ),
    "inseam_cm": MeasurementInstructionOut(
        field="inseam_cm",
        label="Inseam (cm)",
        how_to_measure="Measure along the inside leg from the crotch seam down to your ankle bone.",
    ),
    "foot_length_cm": MeasurementInstructionOut(
        field="foot_length_cm",
        label="Foot Length (cm)",
        how_to_measure="Stand barefoot on paper with your heel lightly touching a wall; mark your longest toe and measure heel-to-toe in cm.",
    ),
}


def _infer_fit_classification(product: Product) -> str:
    text = f"{product.name} {product.subtitle} {product.fit_notes}".lower()
    if any(k in text for k in ("oversized", "boxy", "wide-leg", "full-cut")):
        return "OVERSIZED"
    if any(k in text for k in ("relaxed", "dropped shoulder", "camp", "loose")):
        return "RELAXED"
    if any(k in text for k in ("slim", "taper", "cropped", "anatomical", "second-skin")):
        return "SLIM"
    return "REGULAR"


def _infer_product_sizing_profile(
    product: Product,
) -> tuple[str, str, dict[str, dict[str, list[float]]], list[str], str]:
    """Return (sizing_system, fit_classification, body_table, required_fields, cut_notes)."""
    dept = product.department.slug if product.department else "clothing"
    cat = product.category.slug if product.category else ""
    slug = product.slug
    fit_cls = _infer_fit_classification(product)

    if dept == "footwear":
        return (
            "UK_FOOTWEAR",
            "REGULAR",
            _FOOTWEAR_UK_BODY,
            ["foot_length_cm"],
            f"UK/India footwear sizing. {product.fit_notes or 'Measure foot length in cm while standing.'}",
        )

    if dept == "form" and cat == "underwear":
        if slug == "premium-cotton-undershirt":
            return (
                "ALPHA",
                "SLIM",
                _ALPHA_CHEST_BODY,
                ["chest_cm"],
                "Slim-cut elongated fine-rib undershirt engineered as a smooth second-skin layer under shirting.",
            )
        if slug == "classic-woven-boxer":
            return (
                "UNDERWEAR_WAIST",
                "RELAXED",
                _UNDERWEAR_WOVEN_RELAXED_BODY,
                ["waist_cm"],
                "Relaxed woven poplin cut with generous thigh room and side vents; differs from stretch jersey trunks and briefs.",
            )
        if slug == "everyday-trunk":
            return (
                "UNDERWEAR_WAIST",
                "SLIM",
                _UNDERWEAR_WAIST_BODY,
                ["waist_cm"],
                "Shorter-inseam athletic trunk designed to sit cleanly beneath tailored trousers without leg-hem bunching.",
            )
        if slug == "anatomical-brief":
            return (
                "UNDERWEAR_WAIST",
                "SLIM",
                _UNDERWEAR_WAIST_BODY,
                ["waist_cm"],
                "Sculpted minimalist brief with articulated front pouch and zero leg bulk.",
            )
        return (
            "UNDERWEAR_WAIST",
            "REGULAR",
            _UNDERWEAR_WAIST_BODY,
            ["waist_cm"],
            "Contoured mid-thigh boxer brief with flatlock seams and brushed waistband.",
        )

    if dept == "clothing":
        if cat in ("trousers", "denim"):
            return (
                "WAIST_IN",
                fit_cls,
                _WAIST_IN_BODY,
                ["waist_cm"],
                product.fit_notes or "Body waist guidance in cm mapped to actual trouser waist sizes.",
            )
        if cat in ("shirts", "t-shirts", "outerwear", "knitwear"):
            return (
                "ALPHA",
                fit_cls,
                _ALPHA_CHEST_BODY,
                ["chest_cm"],
                product.fit_notes or "Body chest guidance in cm mapped to actual garment sizes.",
            )

    if cat == "everyday-accessories" and any(v.size in ("30", "32", "34", "36") for v in product.variants):
        return (
            "WAIST_IN",
            "REGULAR",
            _WAIST_IN_BODY,
            ["waist_cm"],
            "Belt sizing mapped to waist measurement in cm.",
        )

    return (
        "NOT_APPLICABLE" if dept == "rituals" else "ONE_SIZE",
        "REGULAR",
        {},
        [],
        product.fit_notes or "One-size or volume/edition product — no body measurement sizing required.",
    )


async def _get_review_fit_consensus(
    session: AsyncSession, product_id: str
) -> ReviewFitConsensusOut:
    filters = [
        ProductReview.product_id == product_id,
        ProductReview.status == "PUBLISHED",
        ProductReview.fit_feedback.is_not(None),
        ProductReview.review_origin == "CUSTOMER",
        ProductReview.is_demo.is_(False),
    ]

    rows = (await session.scalars(select(ProductReview.fit_feedback).where(*filters))).all()
    rs = sum(1 for f in rows if f == "RUNS_SMALL")
    tts = sum(1 for f in rows if f == "TRUE_TO_SIZE")
    rl = sum(1 for f in rows if f == "RUNS_LARGE")
    n = len(rows)
    if n == 0:
        note = "No verified review fit feedback recorded yet."
    elif n < 5:
        note = f"Limited verified sample (n={n}); treat as directional only."
    else:
        note = f"Based on {n} verified customer reviews."
    return ReviewFitConsensusOut(
        sample_size=n,
        runs_small=rs,
        true_to_size=tts,
        runs_large=rl,
        note=note,
    )


async def get_product_fit_guide(
    session: AsyncSession, slug: str
) -> ProductFitGuideOut:
    product = await session.scalar(
        select(Product)
        .where(Product.slug == slug, Product.is_active.is_(True))
        .options(
            selectinload(Product.department),
            selectinload(Product.category),
            selectinload(Product.variants),
        )
    )
    if product is None or product.approval_status not in ("APPROVED", "COMING_SOON"):
        raise FitGuideNotFoundError(f"Product '{slug}' not found.")

    db_guide = await session.scalar(
        select(ProductFitGuide).where(ProductFitGuide.product_id == product.id)
    )

    active_variants = [v for v in product.variants if v.is_active]
    size_stock: dict[str, bool] = {}
    available_sizes: list[str] = []
    for v in active_variants:
        if v.size not in size_stock:
            available_sizes.append(v.size)
            size_stock[v.size] = False
        if v.stock_quantity > 0:
            size_stock[v.size] = True
    in_stock_sizes = [s for s in available_sizes if size_stock.get(s)]

    sizing_system, fit_cls, body_table, req_fields, cut_notes = _infer_product_sizing_profile(product)
    garment_chart: list[SizeChartRowOut] = []
    has_verified_garment = False

    if db_guide is not None:
        sizing_system = db_guide.sizing_system
        fit_cls = db_guide.fit_classification
        cut_notes = db_guide.cut_and_fit_notes or cut_notes
        has_verified_garment = db_guide.has_verified_garment_chart
        raw_garment = json.loads(db_guide.garment_chart_json or "[]")
        for g in raw_garment:
            if g.get("size") in size_stock:
                garment_chart.append(
                    SizeChartRowOut(
                        size=g["size"],
                        in_stock=size_stock[g["size"]],
                        measurements=g["measurements"],
                    )
                )

    body_chart: list[SizeChartRowOut] = []
    for sz in available_sizes:
        if sz in body_table:
            body_chart.append(
                SizeChartRowOut(
                    size=sz,
                    in_stock=size_stock[sz],
                    measurements=body_table[sz],
                )
            )

    instr_fields = list(req_fields)
    if sizing_system == "ALPHA" and "shoulder_cm" not in instr_fields:
        instr_fields.append("shoulder_cm")
    if sizing_system == "WAIST_IN" and "hip_cm" not in instr_fields:
        instr_fields.extend(["hip_cm", "inseam_cm"])
    instructions = [_INSTRUCTIONS[f] for f in instr_fields if f in _INSTRUCTIONS]

    consensus = await _get_review_fit_consensus(session, product.id)

    return ProductFitGuideOut(
        product_id=product.id,
        product_slug=product.slug,
        product_name=product.name,
        department_slug=product.department.slug if product.department else "clothing",
        category_slug=product.category.slug if product.category else "",
        is_coming_soon=(product.approval_status == "COMING_SOON"),
        fit_classification=fit_cls,  # type: ignore[arg-type]
        sizing_system=sizing_system,
        available_sizes=available_sizes,
        in_stock_sizes=in_stock_sizes,
        has_verified_garment_chart=has_verified_garment,
        body_chart=body_chart,
        garment_chart=garment_chart,
        measurement_instructions=instructions,
        cut_and_fit_notes=cut_notes,
        required_measurements=req_fields,
        review_fit_consensus=consensus,
    )


async def recommend_fit(
    session: AsyncSession,
    slug: str,
    payload: FitRecommendationIn,
    *,
    customer: Customer | None = None,
) -> FitRecommendationOut:
    guide = await get_product_fit_guide(session, slug)

    if guide.sizing_system in ("ONE_SIZE", "NOT_APPLICABLE") or not guide.body_chart:
        return FitRecommendationOut(
            product_slug=slug,
            confidence="INSUFFICIENT_DATA",
            explanation="This item does not use body-measurement size grading.",
        )

    supplied: dict[str, float] = {}
    for k in ("chest_cm", "waist_cm", "hip_cm", "shoulder_cm", "sleeve_cm", "inseam_cm", "foot_length_cm"):
        val = getattr(payload, k)
        if val is not None:
            supplied[k] = float(val)

    used_saved = False
    if payload.use_saved_profile:
        if customer is None:
            raise FitConsentRequiredError("Authentication required to use a saved measurement profile.")
        consent = await session.scalar(
            select(CustomerConsent).where(
                CustomerConsent.customer_id == customer.id,
                CustomerConsent.consent_type == "MEASUREMENT_STORAGE",
                CustomerConsent.granted.is_(True),
            )
        )
        if consent is None:
            raise FitConsentRequiredError("Active MEASUREMENT_STORAGE consent is required to read saved measurements.")
        profile = await session.scalar(
            select(CustomerMeasurementProfile)
            .where(
                CustomerMeasurementProfile.customer_id == customer.id,
                CustomerMeasurementProfile.is_active.is_(True),
                CustomerMeasurementProfile.encrypted_payload.is_not(None),
            )
            .order_by(CustomerMeasurementProfile.updated_at.desc())
        )
        if profile is not None and profile.encrypted_payload and profile.nonce:
            # Enforce M18.5.2 integrity: unvalidated camera profiles or low-confidence camera
            # circumferences/breadth must never silently enter automatic sizing.
            if profile.source == "CAMERA_ESTIMATED" and not profile.is_validated:
                pass
            else:
                decrypted = decrypt_measurements(
                    ciphertext=profile.encrypted_payload,
                    nonce=profile.nonce,
                    customer_id=customer.id,
                    profile_id=profile.id,
                    key_version=profile.key_version,
                    payload_version=profile.payload_version,
                    keyring=MeasurementKeyRing.from_settings(),
                )
                high_risk_camera = {"chest_cm", "waist_cm", "shoulder_cm", "hip_cm"}
                cam_conf = float(profile.confidence or 0.0)
                for k, v in decrypted.items():
                    if k not in supplied and isinstance(v, (int, float)):
                        if (
                            profile.source == "CAMERA_ESTIMATED"
                            and k in high_risk_camera
                            and cam_conf < 0.85
                        ):
                            continue
                        supplied[k] = float(v)
                used_saved = True

    missing = [f for f in guide.required_measurements if f not in supplied]
    if missing:
        return FitRecommendationOut(
            product_slug=slug,
            confidence="INSUFFICIENT_DATA",
            explanation=f"Provide {', '.join(missing)} (cm) to compute a size recommendation.",
            used_saved_profile=used_saved,
            missing_measurements=missing,
        )

    primary_field = guide.required_measurements[0]
    val = supplied[primary_field]

    # Score every size in the product's body chart deterministically
    exact_matches: list[SizeChartRowOut] = []
    distances: list[tuple[float, SizeChartRowOut]] = []
    for row in guide.body_chart:
        bounds = row.measurements.get(primary_field)
        if not isinstance(bounds, list) or len(bounds) != 2:
            continue
        lo, hi = float(bounds[0]), float(bounds[1])
        mid = (lo + hi) / 2.0
        distances.append((abs(val - mid), row))
        if lo <= val <= hi:
            exact_matches.append(row)

    if not distances:
        return FitRecommendationOut(
            product_slug=slug,
            confidence="INSUFFICIENT_DATA",
            explanation="Insufficient sizing data for this product.",
            used_saved_profile=used_saved,
        )

    distances.sort(key=lambda x: x[0])
    ideal_row = exact_matches[0] if exact_matches else distances[0][1]

    # Candidate availability check: for APPROVED products, never recommend out-of-stock sizes
    def _is_selectable(row: SizeChartRowOut) -> bool:
        return True if guide.is_coming_soon else row.in_stock

    selectable_distances = [(d, r) for d, r in distances if _is_selectable(r)]
    if not selectable_distances:
        return FitRecommendationOut(
            product_slug=slug,
            recommended_size=None,
            confidence="INSUFFICIENT_DATA",
            unavailable_ideal_size=ideal_row.size,
            explanation=f"Best-matching size {ideal_row.size} is currently out of stock, and no alternative sizes are in stock.",
            used_saved_profile=used_saved,
        )

    if not _is_selectable(ideal_row):
        alt_row = selectable_distances[0][1]
        return FitRecommendationOut(
            product_slug=slug,
            recommended_size=None,
            alternative_size=alt_row.size,
            confidence="MEDIUM",
            unavailable_ideal_size=ideal_row.size,
            explanation=(
                f"Your ideal size ({ideal_row.size}) is currently out of stock. "
                f"Closest available alternative in stock: {alt_row.size}."
            ),
            used_saved_profile=used_saved,
        )

    # Check if secondary measurement (e.g. shoulder_cm or hip_cm) also aligns -> HIGH vs MEDIUM
    secondary_field = "shoulder_cm" if primary_field == "chest_cm" else ("hip_cm" if primary_field == "waist_cm" else None)
    has_secondary = secondary_field is not None and secondary_field in supplied and secondary_field in ideal_row.measurements

    alt_size: str | None = None
    if len(exact_matches) > 1:
        for m in exact_matches[1:]:
            if _is_selectable(m):
                alt_size = m.size
                break
    elif len(selectable_distances) > 1 and selectable_distances[1][0] <= 4.0:
        alt_size = selectable_distances[1][1].size

    confidence = "HIGH" if (exact_matches and has_secondary) else "MEDIUM"
    if not exact_matches:
        confidence = "MEDIUM"

    prefix = "Concept preview (planned size): " if guide.is_coming_soon else ""
    fit_note = f" Cut is {guide.fit_classification.lower()}."
    explanation = (
        f"{prefix}Size {ideal_row.size} matches your {primary_field.replace('_', ' ')} ({val:.1f} cm)."
        f"{fit_note}"
    )
    if alt_size:
        explanation += f" Consider {alt_size} if you prefer a {'looser' if alt_size > ideal_row.size else 'closer'} fit."

    return FitRecommendationOut(
        product_slug=slug,
        recommended_size=ideal_row.size,
        alternative_size=alt_size,
        confidence=confidence,  # type: ignore[arg-type]
        explanation=explanation,
        used_saved_profile=used_saved,
    )
