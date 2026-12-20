"""Deterministic, privacy-first Personalisation Engine (Milestone 14.3)."""

from __future__ import annotations

import json
import math
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    BehaviouralEventModel,
    Customer,
    CustomerConsent,
    CustomerMeasurementProfile,
    CustomerPersonalisationProfileModel,
    Order,
    Product,
    RecentlyViewedItem,
    SavedCollection,
    SavedCollectionItem,
    WardrobeItem,
)
from app.commerce.schemas.personalisation import (
    AttributeProvenanceOut,
    BehaviouralEventIn,
    BehaviouralEventOut,
    PersonalisationConsentIn,
    PersonalisationProfileOut,
    PersonalisationProfileUpdateIn,
    PersonalisedProductOut,
    PersonalisedRecommendationsOut,
)
from app.commerce.schemas.privacy import ConsentUpdateIn
from app.commerce.services.privacy_service import update_consent


@dataclass(frozen=True)
class ScoringWeights:
    explicit: float = 0.35
    wishlist_outfits: float = 0.25
    purchases: float = 0.20
    browsing: float = 0.10
    context: float = 0.10


DEFAULT_WEIGHTS = ScoringWeights()
EVENT_RETENTION_DAYS = 90


def _loads_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        val = json.loads(raw)
        return [str(x) for x in val] if isinstance(val, list) else []
    except Exception:
        return []


def _dumps_list(items: list[str]) -> str:
    cleaned = [x.strip() for x in items if x and x.strip()]
    return json.dumps(list(dict.fromkeys(cleaned)))


def _loads_dict(raw: str | None) -> dict[str, str]:
    if not raw:
        return {}
    try:
        val = json.loads(raw)
        return {str(k): str(v) for k, v in val.items() if str(v).strip()} if isinstance(val, dict) else {}
    except Exception:
        return {}


def _dumps_dict(data: dict[str, str]) -> str:
    cleaned = {str(k).strip(): str(v).strip() for k, v in data.items() if str(k).strip() and str(v).strip()}
    return json.dumps(cleaned)


def _build_profile_intelligence_meta(
    prof: CustomerPersonalisationProfileModel, has_fit: bool
) -> tuple[dict[str, AttributeProvenanceOut], int, int, int]:
    pref_cats = _loads_list(prof.preferred_categories_json)
    pref_colors = _loads_list(prof.preferred_colors_json)
    excl_colors = _loads_list(getattr(prof, "excluded_colors_json", "[]"))
    pref_styles = _loads_list(prof.preferred_styles_json)
    pref_materials = _loads_list(getattr(prof, "preferred_materials_json", "[]"))
    pref_fits = _loads_list(prof.preferred_fits_json)
    pref_occasions = _loads_list(prof.preferred_occasions_json)
    appearance = _loads_dict(getattr(prof, "appearance_preferences_json", "{}"))
    pref_sizes = _loads_dict(getattr(prof, "preferred_sizes_json", "{}"))

    specs: list[tuple[str, bool, str]] = [
        ("preferred_units", True, "Controls measurement display units across Fit Intelligence and Body Profile."),
        ("body_profile", has_fit, "Drives Fit Intelligence size recommendations and 3D avatar proportions."),
        ("preferred_styles", bool(pref_styles), "Ranks garments aligned with your stated aesthetic direction."),
        ("preferred_fits", bool(pref_fits), "Prioritises tailored, relaxed, or boxy silhouettes matching your fit preference."),
        ("preferred_colors", bool(pref_colors), "Boosts garments available in your preferred colourways."),
        ("excluded_colors", bool(excl_colors), "Filters out products whose only colourways are in your exclusions."),
        ("preferred_materials", bool(pref_materials), "Highlights fabrics matching your material preferences."),
        ("appearance_preferences", bool(appearance), "Guides tonal palette & contrast suggestions when opted in."),
        ("budget_range", prof.budget_min_paise is not None or prof.budget_max_paise is not None, "Filters recommendations within your stated INR budget."),
        ("preferred_sizes", bool(pref_sizes), "Pre-selects your preferred sizes across categories."),
        ("preferred_occasions", bool(pref_occasions), "Tailors Personal Stylist outfits for your lifestyle occasions."),
    ]
    provenance: dict[str, AttributeProvenanceOut] = {}
    filled = 0
    for key, is_present, impact in specs:
        if is_present:
            filled += 1
        provenance[key] = AttributeProvenanceOut(
            source="CUSTOMER_CONFIRMED",
            is_validated=is_present,
            confidence=1.0 if is_present else 0.0,
            updated_at=prof.updated_at,
            impact_explanation=impact,
        )
    completeness = int(round((filled / len(specs)) * 100))
    confirmed_count = filled
    inferred_count = 1 if prof.behavioural_consent else 0
    return provenance, completeness, confirmed_count, inferred_count


async def _get_or_create_profile(
    session: AsyncSession, customer: Customer
) -> CustomerPersonalisationProfileModel:
    prof = await session.scalar(
        select(CustomerPersonalisationProfileModel).where(
            CustomerPersonalisationProfileModel.customer_id == customer.id
        )
    )
    if prof is None:
        now = datetime.now(timezone.utc)
        prof = CustomerPersonalisationProfileModel(
            customer_id=customer.id,
            personalisation_consent=False,
            behavioural_consent=False,
            created_at=now,
            updated_at=now,
        )
        session.add(prof)
        await session.flush()
    return prof


async def _has_fit_profile(session: AsyncSession, customer_id: str) -> bool:
    row = await session.scalar(
        select(CustomerMeasurementProfile.id)
        .where(
            CustomerMeasurementProfile.customer_id == customer_id,
            CustomerMeasurementProfile.is_active.is_(True),
        )
        .limit(1)
    )
    return row is not None


async def get_preference_profile(
    session: AsyncSession, customer: Customer
) -> PersonalisationProfileOut:
    prof = await _get_or_create_profile(session, customer)
    await session.commit()
    has_fit = await _has_fit_profile(session, customer.id)
    provenance, completeness, confirmed_count, inferred_count = _build_profile_intelligence_meta(
        prof, has_fit
    )
    units = getattr(prof, "preferred_units", "cm") or "cm"
    return PersonalisationProfileOut(
        customer_id=customer.id,
        personalisation_consent=prof.personalisation_consent,
        behavioural_consent=prof.behavioural_consent,
        preferred_categories=_loads_list(prof.preferred_categories_json),
        preferred_colors=_loads_list(prof.preferred_colors_json),
        excluded_colors=_loads_list(getattr(prof, "excluded_colors_json", "[]")),
        preferred_styles=_loads_list(prof.preferred_styles_json),
        preferred_materials=_loads_list(getattr(prof, "preferred_materials_json", "[]")),
        preferred_fits=_loads_list(prof.preferred_fits_json),
        preferred_occasions=_loads_list(prof.preferred_occasions_json),
        excluded_categories=_loads_list(prof.excluded_categories_json),
        excluded_product_ids=_loads_list(prof.excluded_product_ids_json),
        appearance_preferences=_loads_dict(getattr(prof, "appearance_preferences_json", "{}")),
        preferred_units="in" if units == "in" else "cm",
        preferred_sizes=_loads_dict(getattr(prof, "preferred_sizes_json", "{}")),
        attribute_provenance=provenance,
        completeness_percent=completeness,
        confirmed_count=confirmed_count,
        inferred_count=inferred_count,
        budget_min_paise=prof.budget_min_paise,
        budget_max_paise=prof.budget_max_paise,
        has_fit_profile=has_fit,
        updated_at=prof.updated_at,
    )


async def update_preference_profile(
    session: AsyncSession,
    customer: Customer,
    payload: PersonalisationProfileUpdateIn,
) -> PersonalisationProfileOut:
    prof = await _get_or_create_profile(session, customer)
    if payload.preferred_categories is not None:
        prof.preferred_categories_json = _dumps_list(payload.preferred_categories)
    if payload.preferred_colors is not None:
        prof.preferred_colors_json = _dumps_list(payload.preferred_colors)
    if payload.excluded_colors is not None:
        prof.excluded_colors_json = _dumps_list(payload.excluded_colors)
    if payload.preferred_styles is not None:
        prof.preferred_styles_json = _dumps_list(payload.preferred_styles)
    if payload.preferred_materials is not None:
        prof.preferred_materials_json = _dumps_list(payload.preferred_materials)
    if payload.preferred_fits is not None:
        prof.preferred_fits_json = _dumps_list(payload.preferred_fits)
    if payload.preferred_occasions is not None:
        prof.preferred_occasions_json = _dumps_list(payload.preferred_occasions)
    if payload.excluded_categories is not None:
        prof.excluded_categories_json = _dumps_list(payload.excluded_categories)
    if payload.excluded_product_ids is not None:
        prof.excluded_product_ids_json = _dumps_list(payload.excluded_product_ids)
    if payload.appearance_preferences is not None:
        prof.appearance_preferences_json = _dumps_dict(payload.appearance_preferences)
    if payload.preferred_units is not None:
        prof.preferred_units = payload.preferred_units
    if payload.preferred_sizes is not None:
        prof.preferred_sizes_json = _dumps_dict(payload.preferred_sizes)
    if payload.budget_min_paise is not None:
        prof.budget_min_paise = payload.budget_min_paise
    if payload.budget_max_paise is not None:
        prof.budget_max_paise = payload.budget_max_paise
    prof.updated_at = datetime.now(timezone.utc)
    await session.commit()
    from app.commerce.intelligence.customer_intelligence import invalidate_customer_context

    invalidate_customer_context(customer.id)
    return await get_preference_profile(session, customer)


async def update_personalisation_consent(
    session: AsyncSession,
    customer: Customer,
    payload: PersonalisationConsentIn,
) -> PersonalisationProfileOut:
    prof = await _get_or_create_profile(session, customer)
    if payload.personalisation_consent is not None:
        prof.personalisation_consent = payload.personalisation_consent
        await update_consent(
            session,
            customer_id=customer.id,
            actor_id=customer.id,
            payload=ConsentUpdateIn(
                consent_type="PERSONALISATION",
                granted=payload.personalisation_consent,
                policy_version=payload.policy_version,
            ),
        )
    if payload.behavioural_consent is not None:
        prof.behavioural_consent = payload.behavioural_consent
        await update_consent(
            session,
            customer_id=customer.id,
            actor_id=customer.id,
            payload=ConsentUpdateIn(
                consent_type="BEHAVIOURAL_PERSONALISATION",
                granted=payload.behavioural_consent,
                policy_version=payload.policy_version,
            ),
        )
    prof.updated_at = datetime.now(timezone.utc)
    await session.commit()
    from app.commerce.intelligence.customer_intelligence import invalidate_customer_context

    invalidate_customer_context(customer.id)
    return await get_preference_profile(session, customer)


async def reset_personalisation_profile(
    session: AsyncSession, customer: Customer
) -> PersonalisationProfileOut:
    prof = await _get_or_create_profile(session, customer)
    prof.preferred_categories_json = "[]"
    prof.preferred_colors_json = "[]"
    prof.preferred_styles_json = "[]"
    prof.preferred_fits_json = "[]"
    prof.preferred_occasions_json = "[]"
    prof.excluded_categories_json = "[]"
    prof.excluded_product_ids_json = "[]"
    prof.excluded_colors_json = "[]"
    prof.preferred_materials_json = "[]"
    prof.appearance_preferences_json = "{}"
    prof.preferred_units = "cm"
    prof.preferred_sizes_json = "{}"
    prof.attribute_provenance_json = "{}"
    prof.budget_min_paise = None
    prof.budget_max_paise = None
    prof.updated_at = datetime.now(timezone.utc)
    await session.execute(
        delete(BehaviouralEventModel).where(
            BehaviouralEventModel.customer_id == customer.id
        )
    )
    await session.commit()
    return await get_preference_profile(session, customer)


async def record_behavioural_event(
    session: AsyncSession,
    customer: Customer,
    payload: BehaviouralEventIn,
) -> BehaviouralEventOut:
    prof = await _get_or_create_profile(session, customer)
    if not prof.behavioural_consent:
        return BehaviouralEventOut(
            recorded=False,
            reason="BEHAVIOURAL_PERSONALISATION consent is not enabled.",
        )

    if payload.dedup_key:
        existing = await session.scalar(
            select(BehaviouralEventModel).where(
                BehaviouralEventModel.customer_id == customer.id,
                BehaviouralEventModel.dedup_key == payload.dedup_key,
            )
        )
        if existing is not None:
            return BehaviouralEventOut(
                recorded=False,
                reason="Duplicate event deduplicated.",
                event_id=existing.id,
            )

    now = datetime.now(timezone.utc)
    ev = BehaviouralEventModel(
        id=str(uuid.uuid4()),
        customer_id=customer.id,
        event_type=payload.event_type,
        product_id=payload.product_id,
        category_slug=payload.category_slug,
        search_query=payload.search_query,
        dedup_key=payload.dedup_key,
        expires_at=now + timedelta(days=EVENT_RETENTION_DAYS),
        created_at=now,
    )
    session.add(ev)
    await session.commit()
    return BehaviouralEventOut(
        recorded=True,
        reason="Event recorded.",
        event_id=ev.id,
    )


async def purge_expired_behavioural_events(session: AsyncSession) -> int:
    """Delete expired behavioural events past retention window."""
    now = datetime.now(timezone.utc)
    res = await session.execute(
        delete(BehaviouralEventModel).where(
            BehaviouralEventModel.expires_at < now
        )
    )
    await session.commit()
    return int(res.rowcount or 0)


def _decay_factor(created_at: datetime, now: datetime) -> float:
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    age_days = max(0.0, (now - created_at).total_seconds() / 86400.0)
    return math.exp(-age_days / 30.0)


async def get_personalised_recommendations(
    session: AsyncSession,
    customer: Customer | None,
    *,
    context_department: str | None = None,
    context_category: str | None = None,
    context_product_id: str | None = None,
    limit: int = 6,
    weights: ScoringWeights = DEFAULT_WEIGHTS,
) -> PersonalisedRecommendationsOut:
    # Load all active, approved, purchasable products (never recommend coming-soon or OOS)
    all_prods = (
        await session.scalars(
            select(Product)
            .options(
                selectinload(Product.category),
                selectinload(Product.variants),
                selectinload(Product.images),
            )
            .where(
                Product.is_active.is_(True),
                Product.approval_status == "APPROVED",
            )
        )
    ).all()

    purchasable: list[Product] = []
    for p in all_prods:
        if getattr(p, "is_coming_soon", False):
            continue
        if any(v.is_active and v.stock_quantity > 0 for v in p.variants):
            purchasable.append(p)

    if customer is None:
        items = [
            PersonalisedProductOut(
                product_id=p.id,
                slug=p.slug,
                name=p.name,
                subtitle=p.subtitle,
                category_slug=p.category.slug if p.category else "",
                category_name=p.category.name if p.category else "Catalogue",
                price_paise=p.price_paise,
                primary_image_path=next(
                    (img.image_path for img in p.images if img.is_primary),
                    p.images[0].image_path if p.images else None,
                ),
                score=0.5,
                explicit_reasons=[],
                inferred_reasons=[],
                explanation="Curated AUREN essential.",
            )
            for p in purchasable[:limit]
        ]
        return PersonalisedRecommendationsOut(
            is_personalised=False,
            is_cold_start=True,
            personalisation_consent=False,
            behavioural_consent=False,
            items=items,
        )

    prof = await _get_or_create_profile(session, customer)
    use_explicit = bool(prof.personalisation_consent)
    pref_cats = {c.lower() for c in _loads_list(prof.preferred_categories_json)} if use_explicit else set()
    pref_colors = {c.lower() for c in _loads_list(prof.preferred_colors_json)} if use_explicit else set()
    excl_colors = {c.lower() for c in _loads_list(getattr(prof, "excluded_colors_json", "[]"))} if use_explicit else set()
    pref_styles = {c.lower() for c in _loads_list(prof.preferred_styles_json)} if use_explicit else set()
    pref_materials = {c.lower() for c in _loads_list(getattr(prof, "preferred_materials_json", "[]"))} if use_explicit else set()
    pref_fits = {c.lower() for c in _loads_list(prof.preferred_fits_json)} if use_explicit else set()
    excl_cats = {c.lower() for c in _loads_list(prof.excluded_categories_json)} if use_explicit else set()
    excl_prods = set(_loads_list(prof.excluded_product_ids_json)) if use_explicit else set()

    # Wishlist + Wardrobe signals
    wishlist_cat_scores: dict[str, float] = {}
    wishlist_prod_ids: set[str] = set()
    if prof.personalisation_consent:
        collections = (
            await session.scalars(
                select(SavedCollection)
                .options(selectinload(SavedCollection.items))
                .where(SavedCollection.customer_id == customer.id)
            )
        ).all()
        for col in collections:
            for item in col.items:
                wishlist_prod_ids.add(item.product_id)

        wardrobe_items = (
            await session.scalars(
                select(WardrobeItem).where(
                    WardrobeItem.customer_id == customer.id,
                    WardrobeItem.is_deleted.is_(False),
                )
            )
        ).all()
        for wi in wardrobe_items:
            c_key = wi.category.lower()
            wishlist_cat_scores[c_key] = wishlist_cat_scores.get(c_key, 0.0) + 1.0

    # Purchase history signals
    purchased_cats: dict[str, float] = {}
    purchased_prod_ids: set[str] = set()
    if prof.personalisation_consent:
        orders = (
            await session.scalars(
                select(Order)
                .options(selectinload(Order.items))
                .where(Order.customer_id == customer.id)
            )
        ).all()
        for o in orders:
            for oi in o.items:
                if oi.product_id:
                    purchased_prod_ids.add(oi.product_id)

    # Map product_id -> category_slug for wishlist/purchased
    prod_cat_by_id = {
        p.id: (p.category.slug.lower() if p.category else "") for p in all_prods
    }
    for pid in wishlist_prod_ids:
        c = prod_cat_by_id.get(pid)
        if c:
            wishlist_cat_scores[c] = wishlist_cat_scores.get(c, 0.0) + 1.0
    for pid in purchased_prod_ids:
        c = prod_cat_by_id.get(pid)
        if c:
            purchased_cats[c] = purchased_cats.get(c, 0.0) + 1.0

    # Behavioural / browsing signals with recency decay
    browsing_cat_scores: dict[str, float] = {}
    now = datetime.now(timezone.utc)
    if prof.behavioural_consent:
        events = (
            await session.scalars(
                select(BehaviouralEventModel)
                .where(
                    BehaviouralEventModel.customer_id == customer.id,
                    BehaviouralEventModel.expires_at > now,
                )
                .order_by(BehaviouralEventModel.created_at.desc())
                .limit(100)
            )
        ).all()
        for ev in events:
            w = _decay_factor(ev.created_at, now)
            if ev.event_type in ("WISHLIST_REMOVE", "CART_REMOVE"):
                w = -0.5 * w
            cat_slug = (ev.category_slug or "").lower() or prod_cat_by_id.get(
                ev.product_id or "", ""
            )
            if cat_slug:
                browsing_cat_scores[cat_slug] = (
                    browsing_cat_scores.get(cat_slug, 0.0) + w
                )

        recent_views = (
            await session.scalars(
                select(RecentlyViewedItem)
                .where(RecentlyViewedItem.customer_id == customer.id)
                .order_by(RecentlyViewedItem.viewed_at.desc())
                .limit(20)
            )
        ).all()
        for rv in recent_views:
            c = prod_cat_by_id.get(rv.product_id, "")
            if c:
                browsing_cat_scores[c] = (
                    browsing_cat_scores.get(c, 0.0) + 0.5 * _decay_factor(rv.viewed_at, now)
                )

    has_any_signals = bool(
        pref_cats
        or pref_colors
        or pref_styles
        or wishlist_cat_scores
        or purchased_cats
        or browsing_cat_scores
    )

    scored: list[tuple[float, Product, list[str], list[str]]] = []
    for p in purchasable:
        if p.id == context_product_id or p.id in excl_prods:
            continue
        cat_slug = (p.category.slug if p.category else "").lower()
        cat_name = p.category.name if p.category else "Catalogue"
        if cat_slug in excl_cats or cat_name.lower() in excl_cats:
            continue
        if prof.budget_max_paise is not None and p.price_paise > prof.budget_max_paise:
            continue
        if prof.budget_min_paise is not None and p.price_paise < prof.budget_min_paise:
            continue

        explicit_reasons: list[str] = []
        inferred_reasons: list[str] = []

        # 1. Explicit preference score (0..1)
        exp_score = 0.0
        if cat_slug in pref_cats or cat_name.lower() in pref_cats:
            exp_score += 0.6
            explicit_reasons.append(f"Matches your preferred category ({cat_name})")
        prod_colors = {v.color_name.lower() for v in p.variants if v.color_name}
        if excl_colors and prod_colors and prod_colors.issubset(excl_colors):
            continue
        matched_colors = prod_colors & pref_colors
        if matched_colors:
            exp_score += 0.4
            explicit_reasons.append(
                f"Available in your preferred colour ({', '.join(sorted(matched_colors))})"
            )
        if any(s in p.description.lower() or s in p.subtitle.lower() for s in pref_styles):
            exp_score = min(1.0, exp_score + 0.3)
            explicit_reasons.append("Matches your stated style direction")
        if pref_materials and any(m in (p.fabric_and_care or "").lower() for m in pref_materials):
            exp_score = min(1.0, exp_score + 0.25)
            explicit_reasons.append("Matches your preferred material profile")
        if pref_fits and any(f in (p.fit_notes or "").lower() for f in pref_fits):
            exp_score = min(1.0, exp_score + 0.2)
            explicit_reasons.append("Aligns with your preferred silhouette & fit")

        # 2. Wishlist & wardrobe score (0..1)
        wish_raw = wishlist_cat_scores.get(cat_slug, 0.0)
        wish_score = min(1.0, wish_raw / 2.0) if wish_raw > 0 else 0.0
        if wish_score > 0:
            inferred_reasons.append(f"Complements your saved & wardrobe {cat_name.lower()} pieces")

        # 3. Purchase history score (0..1)
        purch_raw = purchased_cats.get(cat_slug, 0.0)
        purch_score = min(1.0, purch_raw / 2.0) if purch_raw > 0 else 0.0
        if purch_score > 0:
            inferred_reasons.append(f"Aligns with your previous {cat_name.lower()} purchases")

        # 4. Browsing score (0..1, clamped for negative events)
        browse_raw = browsing_cat_scores.get(cat_slug, 0.0)
        browse_score = max(0.0, min(1.0, browse_raw / 2.0))
        if browse_score > 0:
            inferred_reasons.append("Reflects recent browsing interest")

        # 5. Contextual score (0..1)
        ctx_score = 0.0
        if context_category and cat_slug == context_category.lower():
            ctx_score = 1.0
        elif context_department and p.category and p.category.department_id:
            ctx_score = 0.5

        total = (
            weights.explicit * exp_score
            + weights.wishlist_outfits * wish_score
            + weights.purchases * purch_score
            + weights.browsing * browse_score
            + weights.context * ctx_score
        )
        scored.append((round(total, 4), p, explicit_reasons, inferred_reasons))

    # Sort descending by score, deterministic tie-break by slug
    scored.sort(key=lambda row: (-row[0], row[1].slug))

    # Category diversity cap (max 2 per category unless fewer options)
    selected: list[PersonalisedProductOut] = []
    cat_counts: dict[str, int] = {}
    for total, p, exp_r, inf_r in scored:
        cat_slug = p.category.slug if p.category else ""
        if cat_counts.get(cat_slug, 0) >= 2 and len(scored) > limit:
            continue
        cat_counts[cat_slug] = cat_counts.get(cat_slug, 0) + 1
        reasons = exp_r + inf_r
        explanation = (
            "; ".join(reasons)
            if reasons
            else "Curated AUREN essential."
        )
        selected.append(
            PersonalisedProductOut(
                product_id=p.id,
                slug=p.slug,
                name=p.name,
                subtitle=p.subtitle,
                category_slug=cat_slug,
                category_name=p.category.name if p.category else "Catalogue",
                price_paise=p.price_paise,
                primary_image_path=next(
                    (img.image_path for img in p.images if img.is_primary),
                    p.images[0].image_path if p.images else None,
                ),
                score=total,
                explicit_reasons=exp_r,
                inferred_reasons=inf_r,
                explanation=explanation,
            )
        )
        if len(selected) >= limit:
            break

    return PersonalisedRecommendationsOut(
        is_personalised=prof.personalisation_consent and has_any_signals,
        is_cold_start=not has_any_signals,
        personalisation_consent=prof.personalisation_consent,
        behavioural_consent=prof.behavioural_consent,
        items=selected,
    )
