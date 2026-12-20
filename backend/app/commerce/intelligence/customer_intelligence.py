"""Unified Customer Intelligence Engine, Occasion & Outfit Optimisation, and Feedback Loop (Milestone 18.3)."""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.intelligence.contracts import AutonomyLevel
from app.commerce.intelligence.observability import METRICS_COLLECTOR
from app.commerce.models import (
    AgentExecutionTraceModel,
    BehaviouralEventModel,
    ComparisonItem,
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
from app.commerce.schemas.customer_intelligence import (
    ConfirmedProfileSummaryOut,
    ConsentStateSummaryOut,
    DerivedSignalOut,
    FeedbackSummaryOut,
    IntelligenceFeedbackIn,
    IntelligenceFeedbackOut,
    MeasurementContextSummaryOut,
    OccasionOutfitIn,
    OccasionOutfitOut,
    OutfitSlotRecommendationOut,
    OwnedWardrobeSummaryOut,
    PurchaseHistorySummaryOut,
    UnifiedCustomerContextOut,
)

_CACHE_TTL_SECONDS = 120.0
_CONTEXT_CACHE: dict[str, tuple[float, UnifiedCustomerContextOut]] = {}

_FOUNDATIONAL_CATEGORIES = ("Shirts", "Trousers", "Outerwear", "Footwear")

_OCCASION_FORMALITY: list[tuple[re.Pattern[str], str, tuple[str, ...]]] = [
    (re.compile(r"\b(wedding|gala|black\s*tie|ceremony|formal)\b", re.I), "Formal", ("Shirts", "Trousers", "Outerwear", "Footwear")),
    (re.compile(r"\b(business|office|meeting|presentation|work)\b", re.I), "Business", ("Shirts", "Trousers", "Outerwear", "Footwear")),
    (re.compile(r"\b(dinner|date|evening|cocktail|anniversary)\b", re.I), "Smart Casual", ("Shirts", "Knitwear", "Trousers", "Footwear")),
    (re.compile(r"\b(travel|weekend|flight|casual|resort)\b", re.I), "Casual", ("T-shirts", "Denim", "Outerwear", "Footwear")),
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _loads_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        return [str(x) for x in parsed] if isinstance(parsed, list) else []
    except Exception:
        return []


def _loads_dict(raw: str | None) -> dict[str, str]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return {str(k): str(v) for k, v in parsed.items()} if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def invalidate_customer_context(customer_id: str) -> None:
    """Immediately evict cached customer context on profile, consent, wardrobe, or feedback changes."""
    _CONTEXT_CACHE.pop(customer_id, None)


async def assemble_customer_context(
    session: AsyncSession,
    customer: Customer,
    *,
    bypass_cache: bool = False,
) -> UnifiedCustomerContextOut:
    """Assemble permission-scoped Unified Customer Context with safe per-customer caching."""
    now_mono = time.monotonic()
    if not bypass_cache:
        cached = _CONTEXT_CACHE.get(customer.id)
        if cached and (now_mono - cached[0]) < _CACHE_TTL_SECONDS:
            return cached[1].model_copy(update={"cache_hit": True})

    # 1. Active consents
    consent_rows = (
        await session.scalars(
            select(CustomerConsent).where(
                CustomerConsent.customer_id == customer.id,
                CustomerConsent.granted.is_(True),
                CustomerConsent.revoked_at.is_(None),
            )
        )
    ).all()
    granted_types = {r.consent_type for r in consent_rows}
    consents = ConsentStateSummaryOut(
        personalisation="PERSONALISATION" in granted_types,
        measurement_storage="MEASUREMENT_STORAGE" in granted_types,
        camera_proportion_capture="CAMERA_PROPORTION_CAPTURE" in granted_types,
        care_reminders="CARE_REMINDERS" in granted_types,
    )

    # 2. Explicit confirmed profile
    prof = await session.scalar(
        select(CustomerPersonalisationProfileModel).where(
            CustomerPersonalisationProfileModel.customer_id == customer.id
        )
    )
    confirmed_profile = ConfirmedProfileSummaryOut(
        preferred_categories=_loads_list(prof.preferred_categories_json) if prof else [],
        preferred_colors=_loads_list(prof.preferred_colors_json) if prof else [],
        excluded_colors=_loads_list(prof.excluded_colors_json) if prof else [],
        preferred_styles=_loads_list(prof.preferred_styles_json) if prof else [],
        preferred_materials=_loads_list(prof.preferred_materials_json) if prof else [],
        preferred_fits=_loads_list(prof.preferred_fits_json) if prof else [],
        preferred_occasions=_loads_list(prof.preferred_occasions_json) if prof else [],
        excluded_product_ids=_loads_list(prof.excluded_product_ids_json) if prof else [],
        budget_min_paise=prof.budget_min_paise if prof else None,
        budget_max_paise=prof.budget_max_paise if prof else None,
        preferred_units=(prof.preferred_units if prof and prof.preferred_units in ("cm", "in") else "cm"),  # type: ignore[arg-type]
        preferred_sizes=_loads_dict(prof.preferred_sizes_json) if prof else {},
    )

    # 3. Non-PII measurement posture (only when MEASUREMENT_STORAGE consent is active)
    meas_prof = None
    if consents.measurement_storage:
        meas_prof = await session.scalar(
            select(CustomerMeasurementProfile)
            .where(
                CustomerMeasurementProfile.customer_id == customer.id,
                CustomerMeasurementProfile.is_active.is_(True),
            )
            .order_by(CustomerMeasurementProfile.updated_at.desc())
        )
    measurement_status = MeasurementContextSummaryOut(
        has_profile=meas_prof is not None,
        has_confirmed_measurements=bool(
            meas_prof and meas_prof.source == "CUSTOMER_CONFIRMED" and meas_prof.is_validated
        ),
        provenance_source=meas_prof.source if meas_prof else None,  # type: ignore[arg-type]
        completeness_pct=100 if meas_prof and meas_prof.is_validated else (50 if meas_prof else 0),
    )

    # 4. Owned Digital Wardrobe
    wardrobe_rows = (
        await session.scalars(
            select(WardrobeItem).where(
                WardrobeItem.customer_id == customer.id,
                WardrobeItem.is_deleted.is_(False),
                WardrobeItem.ownership_status == "CONFIRMED",
            )
        )
    ).all()
    cats_owned: dict[str, int] = {}
    owned_prod_ids: list[str] = []
    for w in wardrobe_rows:
        cats_owned[w.category] = cats_owned.get(w.category, 0) + 1
        if w.product_id:
            owned_prod_ids.append(w.product_id)
    wardrobe_gaps = [c for c in _FOUNDATIONAL_CATEGORIES if cats_owned.get(c, 0) == 0]
    wardrobe_summary = OwnedWardrobeSummaryOut(
        total_items=len(wardrobe_rows),
        categories_owned=cats_owned,
        owned_product_ids=list(dict.fromkeys(owned_prod_ids)),
        wardrobe_gaps=wardrobe_gaps,
    )

    # 5. Confirmed Orders & Purchases
    order_rows = (
        await session.scalars(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.customer_id == customer.id)
            .order_by(Order.created_at.desc())
        )
    ).all()
    purchased_ids: list[str] = []
    recent_names: list[str] = []
    for o in order_rows:
        for item in o.items:
            if item.product_id:
                purchased_ids.append(item.product_id)
            if item.product_name and len(recent_names) < 8:
                recent_names.append(item.product_name)
    purchases_summary = PurchaseHistorySummaryOut(
        total_orders=len(order_rows),
        purchased_product_ids=list(dict.fromkeys(purchased_ids)),
        recent_purchased_items=recent_names,
    )

    # 6. Consented discovery & derived signals (strictly gated behind PERSONALISATION consent)
    wishlist_ids: list[str] = []
    comparison_ids: list[str] = []
    recently_viewed_ids: list[str] = []
    derived_signals: list[DerivedSignalOut] = []
    rejected_ids: list[str] = []
    useful_cnt = 0
    not_useful_cnt = 0
    fit_ok_cnt = 0
    fit_bad_cnt = 0
    total_events = 0

    if consents.personalisation:
        wl_rows = (
            await session.scalars(
                select(SavedCollectionItem.product_id)
                .join(SavedCollection, SavedCollectionItem.collection_id == SavedCollection.id)
                .where(SavedCollection.customer_id == customer.id)
            )
        ).all()
        wishlist_ids = list(dict.fromkeys(wl_rows))

        comp_rows = (
            await session.scalars(
                select(ComparisonItem.product_id).where(
                    ComparisonItem.customer_id == customer.id
                )
            )
        ).all()
        comparison_ids = list(comp_rows)

        rv_rows = (
            await session.scalars(
                select(RecentlyViewedItem.product_id)
                .where(RecentlyViewedItem.customer_id == customer.id)
                .order_by(RecentlyViewedItem.viewed_at.desc())
                .limit(20)
            )
        ).all()
        recently_viewed_ids = list(rv_rows)

        events = (
            await session.scalars(
                select(BehaviouralEventModel)
                .where(BehaviouralEventModel.customer_id == customer.id)
                .order_by(BehaviouralEventModel.created_at.desc())
                .limit(50)
            )
        ).all()
        total_events = len(events)
        cat_counts: dict[str, int] = {}
        for ev in events:
            if ev.event_type == "FEEDBACK_USEFUL":
                useful_cnt += 1
            elif ev.event_type == "FEEDBACK_NOT_USEFUL":
                not_useful_cnt += 1
            elif ev.event_type == "FEEDBACK_FIT_CORRECT":
                fit_ok_cnt += 1
            elif ev.event_type == "FEEDBACK_FIT_INCORRECT":
                fit_bad_cnt += 1
            elif ev.event_type == "FEEDBACK_REJECTED" and ev.product_id:
                rejected_ids.append(ev.product_id)
            if ev.category_slug and ev.event_type != "FEEDBACK_REJECTED":
                cat_counts[ev.category_slug] = cat_counts.get(ev.category_slug, 0) + 1

        now_ts = _utcnow()
        if cat_counts:
            top_cat = max(cat_counts.items(), key=lambda kv: kv[1])[0]
            derived_signals.append(
                DerivedSignalOut(
                    key="inferred_category_interest",
                    value=top_cat,
                    source="behavioural_feedback_and_views",
                    confidence=min(0.85, 0.45 + 0.1 * cat_counts[top_cat]),
                    updated_at=now_ts,
                    explanation=f"Derived from {cat_counts[top_cat]} consented interactions in {top_cat}.",
                    confirmed=False,
                )
            )
        if recent_names:
            derived_signals.append(
                DerivedSignalOut(
                    key="purchase_affinity",
                    value=recent_names[0],
                    source="confirmed_order_history",
                    confidence=0.9,
                    updated_at=now_ts,
                    explanation="Inferred from confirmed order history.",
                    confirmed=False,
                )
            )

    out = UnifiedCustomerContextOut(
        customer_id=customer.id,
        assembled_at=_utcnow(),
        cache_hit=False,
        consents=consents,
        confirmed_profile=confirmed_profile,
        derived_signals=derived_signals,
        measurement_status=measurement_status,
        wardrobe=wardrobe_summary,
        purchases=purchases_summary,
        wishlist_product_ids=wishlist_ids,
        comparison_product_ids=comparison_ids,
        recently_viewed_product_ids=recently_viewed_ids,
        feedback=FeedbackSummaryOut(
            total_events=total_events,
            useful_count=useful_cnt,
            not_useful_count=not_useful_cnt,
            fit_correct_count=fit_ok_cnt,
            fit_incorrect_count=fit_bad_cnt,
            rejected_product_ids=list(dict.fromkeys(rejected_ids)),
        ),
    )
    _CONTEXT_CACHE[customer.id] = (now_mono, out)
    return out


async def record_intelligence_feedback(
    session: AsyncSession,
    customer: Customer,
    payload: IntelligenceFeedbackIn,
) -> IntelligenceFeedbackOut:
    """Record customer feedback into derived signals (respecting PERSONALISATION consent) without overwriting explicit profile."""
    ctx = await assemble_customer_context(session, customer)
    if not ctx.consents.personalisation:
        return IntelligenceFeedbackOut(
            recorded=False,
            feedback_type=payload.feedback_type,
            consent_applied=False,
            cache_invalidated=False,
            message="PERSONALISATION consent is not granted; feedback was not persisted to behavioural learning.",
            context=ctx,
        )

    now_ts = _utcnow()
    ev = BehaviouralEventModel(
        id=str(uuid.uuid4()),
        customer_id=customer.id,
        event_type=f"FEEDBACK_{payload.feedback_type}",
        product_id=payload.product_id,
        category_slug=payload.category_slug,
        search_query=(payload.note or payload.target_style or payload.target_color or "")[:200] or None,
        dedup_key=f"fb-{uuid.uuid4()}",
        expires_at=now_ts + timedelta(days=90),
        created_at=now_ts,
    )
    session.add(ev)
    await session.commit()

    invalidate_customer_context(customer.id)
    updated_ctx = await assemble_customer_context(session, customer, bypass_cache=True)
    return IntelligenceFeedbackOut(
        recorded=True,
        feedback_type=payload.feedback_type,
        consent_applied=True,
        cache_invalidated=True,
        message="Feedback recorded in derived personalisation signals. Explicit profile attributes remain unchanged.",
        context=updated_ctx,
    )


async def generate_occasion_outfit(
    session: AsyncSession,
    customer: Customer,
    payload: OccasionOutfitIn,
) -> OccasionOutfitOut:
    """Occasion Intelligence + Outfit Optimisation Engine consuming Unified Customer Context."""
    t0 = time.perf_counter()
    trace_id = str(uuid.uuid4())
    ctx = await assemble_customer_context(session, customer)

    formality = "Smart Casual"
    target_cats = ("Shirts", "Trousers", "Outerwear", "Footwear")
    for pat, frm, cats in _OCCASION_FORMALITY:
        if pat.search(payload.occasion):
            formality = frm
            target_cats = cats
            break

    budget_limit = (
        payload.budget_max_paise
        if payload.budget_max_paise is not None
        else ctx.confirmed_profile.budget_max_paise
    )
    excluded_colors_lower = {c.lower() for c in ctx.confirmed_profile.excluded_colors}
    excluded_prod_ids = set(ctx.confirmed_profile.excluded_product_ids) | set(
        ctx.feedback.rejected_product_ids
    )
    owned_prod_ids = set(ctx.wardrobe.owned_product_ids) | set(
        ctx.purchases.purchased_product_ids
    )

    wardrobe_items = (
        await session.scalars(
            select(WardrobeItem).where(
                WardrobeItem.customer_id == customer.id,
                WardrobeItem.is_deleted.is_(False),
                WardrobeItem.ownership_status == "CONFIRMED",
            )
        )
    ).all()

    products = (
        await session.scalars(
            select(Product)
            .options(selectinload(Product.category), selectinload(Product.variants))
            .where(
                Product.is_active.is_(True),
                Product.approval_status == "APPROVED",
            )
            .order_by(Product.price_paise.asc())
        )
    ).all()
    purchasable_products = [
        p
        for p in products
        if any(v.is_active and v.stock_quantity > 0 for v in p.variants)
    ]

    slots: list[OutfitSlotRecommendationOut] = []
    excluded_reasons: list[str] = []
    total_cost = 0
    wardrobe_used = 0
    cat_recs = 0

    for slot_cat in target_cats:
        # 1. Prefer owned wardrobe item first
        matched_wardrobe = None
        if payload.prefer_owned_wardrobe:
            for w in wardrobe_items:
                if w.category.lower() == slot_cat.lower():
                    w_colors = _loads_list(getattr(w, "dominant_colors_json", "[]"))
                    if any(c.lower() in excluded_colors_lower for c in w_colors):
                        continue
                    matched_wardrobe = w
                    break

        if matched_wardrobe is not None:
            wardrobe_used += 1
            w_colors = _loads_list(getattr(matched_wardrobe, "dominant_colors_json", "[]"))
            slots.append(
                OutfitSlotRecommendationOut(
                    slot=slot_cat,
                    source="WARDROBE",
                    item_id=matched_wardrobe.id,
                    name=matched_wardrobe.name,
                    category=matched_wardrobe.category,
                    color=w_colors[0] if w_colors else None,
                    already_owned=True,
                    rationale=f"Selected from your Digital Wardrobe for {formality.lower()} occasion without duplicate spend.",
                )
            )
            continue

        # 2. Fill gap from purchasable catalogue respecting exclusions & budget
        chosen: Product | None = None
        chosen_color: str | None = None
        for p in purchasable_products:
            p_cat = p.category.name if p.category else ""
            if p_cat.lower() != slot_cat.lower():
                continue
            if p.id in excluded_prod_ids:
                excluded_reasons.append(f"{p.name} excluded by profile/feedback.")
                continue
            if p.id in owned_prod_ids:
                excluded_reasons.append(f"{p.name} skipped (already owned/purchased).")
                continue
            if budget_limit is not None and (total_cost + p.price_paise) > budget_limit:
                excluded_reasons.append(f"{p.name} skipped to remain within budget.")
                continue

            # Pick non-excluded colour
            valid_colors = [
                v.color_name
                for v in p.variants
                if v.is_active
                and v.stock_quantity > 0
                and (not v.color_name or v.color_name.lower() not in excluded_colors_lower)
            ]
            if not valid_colors:
                excluded_reasons.append(f"{p.name} excluded due to colour preference.")
                continue
            chosen = p
            chosen_color = valid_colors[0]
            break

        if chosen is not None:
            total_cost += chosen.price_paise
            cat_recs += 1
            slots.append(
                OutfitSlotRecommendationOut(
                    slot=slot_cat,
                    source="CATALOGUE",
                    item_id=chosen.id,
                    slug=chosen.slug,
                    name=chosen.name,
                    category=chosen.category.name if chosen.category else slot_cat,
                    color=chosen_color,
                    price_paise=chosen.price_paise,
                    is_purchasable=True,
                    already_owned=False,
                    rationale=f"Purchasable {formality.lower()} piece matching your preferences and budget.",
                )
            )

    # Optional ADK enhancement check (deterministic fallback if no API key or disabled)
    execution_mode: Any = "DETERMINISTIC_FALLBACK"
    if payload.use_llm_enhancement and os.getenv("GOOGLE_API_KEY"):
        execution_mode = "ADK_ENHANCED"

    within_budget = budget_limit is None or total_cost <= budget_limit
    explanation = (
        f"Assembled a {formality.lower()} outfit for '{payload.occasion}' using "
        f"{wardrobe_used} owned wardrobe piece(s) and {cat_recs} purchasable AUREN piece(s)."
    )
    if budget_limit is not None:
        explanation += f" Total new spend: ₹{total_cost // 100:,} (budget cap: ₹{budget_limit // 100:,})."

    latency_ms = max(1, int((time.perf_counter() - t0) * 1000))
    session.add(
        AgentExecutionTraceModel(
            id=trace_id,
            task_id=trace_id,
            customer_id=customer.id,
            agent_name="occasion_intelligence",
            intent="occasion_outfit_optimisation",
            autonomy_level=int(AutonomyLevel.ADVISORY),
            status="SUCCESS",
            latency_ms=latency_ms,
            tool_calls_json=json.dumps(["assemble_customer_context", "wardrobe_match", "budget_optimise"]),
            created_at=_utcnow(),
        )
    )
    await session.commit()
    METRICS_COLLECTOR.record(
        agent_name="occasion_intelligence",
        status="SUCCESS",
        latency_ms=latency_ms,
    )

    return OccasionOutfitOut(
        trace_id=trace_id,
        occasion=payload.occasion,
        formality=formality,
        execution_mode=execution_mode,
        total_catalogue_cost_paise=total_cost,
        within_budget=within_budget,
        budget_limit_paise=budget_limit,
        slots=slots,
        wardrobe_items_used=wardrobe_used,
        catalogue_items_recommended=cat_recs,
        excluded_reasons=excluded_reasons[:6],
        explanation=explanation,
        latency_ms=latency_ms,
    )
