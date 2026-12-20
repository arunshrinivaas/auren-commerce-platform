"""Google ADK Personal Stylist Specialist Agent & Outfit Recommendation Engine (Milestone 13.2)."""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime, timezone

from google.adk.agents import Agent as AdkAgent
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.intelligence.contracts import AgentTask, AutonomyLevel
from app.commerce.intelligence.gateway import (
    GatewayError,
    GatewayNotFoundError,
    GatewayPermissionError,
    TaskGateway,
)
from app.commerce.intelligence.registry import build_default_registry
from app.commerce.models import (
    AgentExecutionTraceModel,
    Customer,
    Product,
    StylistOutfitRecordModel,
    StylistRecommendationModel,
)
from app.commerce.rag.safety import detect_unsafe_intent
from app.commerce.schemas.fit import FitRecommendationIn
from app.commerce.schemas.stylist import (
    StylistOutfitOut,
    StylistProductRecOut,
    StylistRecommendIn,
    StylistRecommendOut,
    StylistSaveOutfitOut,
    StylistSlotItemOut,
)
from app.commerce.schemas.wardrobe import WardrobeItemOut, WardrobeOutfitCreateIn
from app.commerce.services.wardrobe_service import (
    WardrobeValidationError,
    create_wardrobe_outfit,
    list_wardrobe_items,
    list_wardrobe_outfits,
)

personal_stylist_adk_agent = AdkAgent(
    name="personal_stylist",
    model="gemini-2.5-flash",
    description="AUREN Personal Stylist specialist creating wardrobe-first outfit combinations and gap-fill recommendations.",
    instruction=(
        "Prioritise garments already owned in the customer's Digital Wardrobe. "
        "Never invent wardrobe items, prices, stock, or unconfirmed materials. "
        "Only recommend AUREN products where is_purchasable=True."
    ),
)

_TOP_CATS = {"Shirts", "T-shirts", "Knitwear"}
_BOTTOM_CATS = {"Trousers", "Denim"}
_FOOTWEAR_CATS = {"Footwear"}
_OUTERWEAR_CATS = {"Outerwear"}
_ACCESSORY_CATS = {"Accessories", "Jewellery", "Bags"}

_OCCASION_RULES: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"\b(wedding|reception|gala|black\s*tie|ceremony)\b", re.I), "Wedding / Formal Reception", "Formal"),
    (re.compile(r"\b(dinner\s*date|date\s*night|date|anniversary|cocktail|evening)\b", re.I), "Dinner Date / Evening", "Smart Casual"),
    (re.compile(r"\b(business|meeting|office|work|presentation|conference)\b", re.I), "Business / Office", "Business"),
    (re.compile(r"\b(travel|flight|weekend\s*trip|vacation|resort)\b", re.I), "Travel / Weekend", "Casual"),
]

_SLOT_TO_CATEGORY_NAMES: dict[str, tuple[str, ...]] = {
    "Top": ("Shirts", "T-shirts", "Knitwear"),
    "Bottom": ("Trousers", "Denim"),
    "Footwear": ("Footwear", "Loafers & Derbies", "Sneakers", "Boots & Sandals"),
    "Outerwear": ("Outerwear",),
    "Accessories": ("Accessories", "Leather Objects", "Everyday Accessories"),
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _infer_occasion_and_formality(prompt: str, explicit_occasion: str | None) -> tuple[str, str, list[str]]:
    text = f"{explicit_occasion or ''} {prompt}".strip()
    assumptions: list[str] = []
    for pat, occ_label, formality in _OCCASION_RULES:
        if pat.search(text):
            if not explicit_occasion:
                assumptions.append(f"Inferred occasion '{occ_label}' ({formality}) from your request.")
            return occ_label, formality, assumptions
    assumptions.append("Assumed a versatile Smart Casual setting since no specific dress code was supplied.")
    return (explicit_occasion.strip() if explicit_occasion else "Smart Casual Outing"), "Smart Casual", assumptions


def _to_owned_slot(slot_name: str, item: WardrobeItemOut) -> StylistSlotItemOut:
    img_url = (
        f"/api/commerce{item.images[0].url.replace('/api/v1', '')}"
        if item.images
        else item.product_image_path
    )
    return StylistSlotItemOut(
        slot=slot_name,
        status="OWNED",
        wardrobe_item_id=item.id,
        name=item.name,
        category=item.category,
        colors=item.attributes.dominant_colors,
        image_url=img_url,
        attribute_confirmed=item.attributes.customer_confirmed,
    )


def _to_gap_slot(slot_name: str, missing_cat: str) -> StylistSlotItemOut:
    return StylistSlotItemOut(
        slot=slot_name,
        status="GAP",
        wardrobe_item_id=None,
        name=f"Missing {missing_cat}",
        category=missing_cat,
        colors=[],
        image_url=None,
        attribute_confirmed=False,
    )


async def _find_purchasable_products_for_slot(
    session: AsyncSession,
    slot_name: str,
    *,
    budget_max_paise: int | None,
    limit: int = 2,
) -> list[StylistProductRecOut]:
    cat_names = _SLOT_TO_CATEGORY_NAMES.get(slot_name, ("Shirts",))
    stmt = (
        select(Product)
        .options(
            selectinload(Product.category),
            selectinload(Product.images),
            selectinload(Product.variants),
        )
        .where(
            Product.is_active.is_(True),
            Product.approval_status == "APPROVED",
        )
    )
    if budget_max_paise is not None:
        stmt = stmt.where(Product.price_paise <= budget_max_paise)

    products = (await session.scalars(stmt)).unique().all()
    matches: list[StylistProductRecOut] = []
    for prod in products:
        cat_name = prod.category.name if prod.category else ""
        if cat_name not in cat_names and slot_name.lower() not in cat_name.lower():
            # Allow Footwear / Accessories fallback across approved RTW
            if slot_name == "Footwear" and "footwear" not in cat_name.lower():
                continue
            elif slot_name != "Footwear" and cat_name not in cat_names:
                continue

        in_stock_variants = [v for v in prod.variants if v.is_active and v.stock_quantity > 0]
        if not in_stock_variants:
            continue

        prim = sorted(prod.images, key=lambda x: (not x.is_primary, x.id))
        colors = list(dict.fromkeys(v.color_name for v in in_stock_variants if v.color_name))
        matches.append(
            StylistProductRecOut(
                product_id=prod.id,
                slug=prod.slug,
                name=prod.name,
                category_name=cat_name or slot_name,
                price_paise=prod.price_paise,
                currency=prod.currency,
                is_purchasable=True,
                primary_image_path=prim[0].image_path if prim else None,
                available_colors=colors,
                complement_reason=(
                    f"Verified in-stock {cat_name or slot_name} piece to complete the {slot_name.lower()} gap."
                ),
            )
        )
        if len(matches) >= limit:
            break
    return matches


def _pick_rotated(items: list[WardrobeItemOut], idx: int) -> WardrobeItemOut | None:
    if not items:
        return None
    return items[idx % len(items)]


async def generate_stylist_recommendations(
    session: AsyncSession,
    customer: Customer,
    payload: StylistRecommendIn,
    *,
    variant_offset: int = 0,
) -> StylistRecommendOut:
    t0 = time.monotonic()
    unsafe = detect_unsafe_intent(payload.prompt)
    if unsafe:
        raise GatewayPermissionError(unsafe)

    registry = build_default_registry()
    gateway = TaskGateway(registry)
    context = await gateway.build_context(session, customer=customer)
    cap = gateway.authorize_agent(context, "personal_stylist")
    gateway.authorize_autonomy(context, cap, AutonomyLevel.ADVISORY)

    gateway.authorize_tool(context, cap, "list_wardrobe_items")
    gateway.authorize_tool(context, cap, "list_wardrobe_outfits")
    gateway.authorize_tool(context, cap, "search_purchasable_products")

    from app.commerce.intelligence.customer_intelligence import assemble_customer_context

    unified_ctx = await assemble_customer_context(session, customer)
    occasion, formality, assumptions = _infer_occasion_and_formality(
        payload.prompt, payload.occasion
    )
    if payload.weather:
        assumptions.append(f"Factored weather context: {payload.weather}.")
    budget_paise = (
        payload.budget_max_inr * 100
        if payload.budget_max_inr
        else unified_ctx.confirmed_profile.budget_max_paise
    )
    if budget_paise:
        assumptions.append(f"Filtered catalogue gap recommendations under ₹{budget_paise // 100:,}.")
    excluded_prod_ids = set(unified_ctx.confirmed_profile.excluded_product_ids) | set(
        unified_ctx.feedback.rejected_product_ids
    )
    if unified_ctx.confirmed_profile.preferred_styles:
        assumptions.append(
            f"Aligned with profile styles: {', '.join(unified_ctx.confirmed_profile.preferred_styles[:3])}."
        )

    async def _compose() -> tuple[list[StylistOutfitOut], int]:
        wardrobe_res = await list_wardrobe_items(session, customer)
        await list_wardrobe_outfits(session, customer)
        owned = wardrobe_res.items

        tops = [it for it in owned if it.category in _TOP_CATS]
        bottoms = [it for it in owned if it.category in _BOTTOM_CATS]
        footwear = [it for it in owned if it.category in _FOOTWEAR_CATS]
        outerwear = [it for it in owned if it.category in _OUTERWEAR_CATS]
        accessories = [it for it in owned if it.category in _ACCESSORY_CATS]

        # Pre-fetch purchasable gap candidates per slot (verified is_purchasable=True)
        gap_cache: dict[str, list[StylistProductRecOut]] = {}
        for slot_label in ("Top", "Bottom", "Footwear", "Outerwear", "Accessories"):
            raw_gaps = await _find_purchasable_products_for_slot(
                session, slot_label, budget_max_paise=budget_paise, limit=5
            )
            gap_cache[slot_label] = [
                g for g in raw_gaps if g.product_id not in excluded_prod_ids
            ][:3]

        combo_titles = (
            ("Architectural Minimal", "Relaxed Evening"),
            ("Tailored Contrast", "Understated Classic"),
            ("Layered Editorial", "Modern Smart Casual"),
        )

        outfits: list[StylistOutfitOut] = []
        for idx in range(3):
            rot = idx + variant_offset
            top_item = _pick_rotated(tops, rot)
            bot_item = _pick_rotated(bottoms, rot)
            foot_item = _pick_rotated(footwear, rot)
            outer_item = _pick_rotated(outerwear, rot) if (idx != 1 or payload.weather) else None
            acc_item = _pick_rotated(accessories, rot)

            top_slot = _to_owned_slot("Top", top_item) if top_item else _to_gap_slot("Top", "Shirt / Knit")
            bot_slot = _to_owned_slot("Bottom", bot_item) if bot_item else _to_gap_slot("Bottom", "Trousers / Denim")
            foot_slot = _to_owned_slot("Footwear", foot_item) if foot_item else _to_gap_slot("Footwear", "Footwear")
            outer_slot = _to_owned_slot("Outerwear", outer_item) if outer_item else None
            acc_slots = [_to_owned_slot("Accessories", acc_item)] if acc_item else []

            missing: list[str] = []
            recs: list[StylistProductRecOut] = []
            seen_rec_ids: set[str] = set()

            for slot_label, slot_obj in (("Top", top_slot), ("Bottom", bot_slot), ("Footwear", foot_slot)):
                if slot_obj.status == "GAP":
                    missing.append(slot_obj.category)
                    for cand in gap_cache[slot_label]:
                        if cand.product_id not in seen_rec_ids:
                            seen_rec_ids.add(cand.product_id)
                            recs.append(cand)
                            break

            # Optional complementary accessory recommendation if wardrobe has no accessories
            if not acc_slots and gap_cache["Accessories"]:
                for cand in gap_cache["Accessories"]:
                    if cand.product_id not in seen_rec_ids:
                        seen_rec_ids.add(cand.product_id)
                        recs.append(cand)
                        break

            owned_slots = [s for s in (top_slot, bot_slot, foot_slot, outer_slot) if s and s.status == "OWNED"]
            owned_count = len(owned_slots)
            confirmed_count = sum(1 for s in owned_slots if s.attribute_confirmed)
            score = round(min(0.96, 0.35 + (owned_count * 0.16) + (confirmed_count * 0.04)), 2)

            owned_colors = [c for s in owned_slots for c in s.colors]
            palette_desc = (
                f"Anchored around {', '.join(dict.fromkeys(owned_colors[:3]))} from your wardrobe"
                if owned_colors
                else "Balanced neutral palette ready to anchor with core staples"
            )
            title_pair = combo_titles[idx % len(combo_titles)]
            outfit_name = f"{title_pair[0]} · {occasion.split('/')[0].strip()}"

            styling_text = (
                f"Uses {owned_count} owned wardrobe {'piece' if owned_count == 1 else 'pieces'} "
                f"({', '.join(s.name for s in owned_slots) if owned_slots else 'none yet'}) "
                f"suited for a {formality.lower()} {occasion.lower()}."
            )
            if missing:
                styling_text += f" Identifies {len(missing)} wardrobe gap(s): {', '.join(missing)}."

            outfits.append(
                StylistOutfitOut(
                    outfit_id=str(uuid.uuid4()),
                    name=outfit_name,
                    occasion_suitability=occasion,
                    formality_level=formality,
                    top=top_slot,
                    bottom=bot_slot,
                    footwear=foot_slot,
                    outerwear=outer_slot,
                    accessories=acc_slots,
                    colour_coordination=palette_desc,
                    styling_explanation=styling_text,
                    suitability_score=score,
                    score_basis=f"{owned_count} owned core pieces ({confirmed_count} customer-confirmed) matched to {formality}.",
                    missing_pieces=missing,
                    recommended_products=recs,
                )
            )

        # Enrich recommended products with safe fit guidance (never exposing raw measurements)
        from app.commerce.services.fit_service import recommend_fit

        fit_cache: dict[str, tuple[str | None, str | None]] = {}
        for outfit in outfits:
            for rec in outfit.recommended_products:
                if rec.slug not in fit_cache:
                    try:
                        fit_res = await recommend_fit(
                            session,
                            rec.slug,
                            FitRecommendationIn(use_saved_profile=True),
                            customer=customer,
                        )
                        safe_note = re.sub(
                            r"\s*\(\d+(?:\.\d+)?\s*cm\)", "", fit_res.explanation
                        )
                        fit_cache[rec.slug] = (fit_res.recommended_size, safe_note)
                    except Exception:
                        fit_cache[rec.slug] = (None, None)
                rec_size, fit_note = fit_cache[rec.slug]
                rec.recommended_size = rec_size
                rec.fit_note = fit_note

        return outfits, len(owned)

    outfits, owned_total = await gateway.run_with_deadline(
        _compose(), min(context.request_deadline_seconds, cap.default_timeout_seconds)
    )

    clarification = (
        "Add garments to My Wardrobe to prioritise pieces you already own."
        if owned_total == 0
        else None
    )
    now = _utcnow()
    trace_id = str(uuid.uuid4())
    rec_id = str(uuid.uuid4())
    latency_ms = int((time.monotonic() - t0) * 1000)

    session.add(
        AgentExecutionTraceModel(
            id=trace_id,
            task_id=str(uuid.uuid4()),
            customer_id=customer.id,
            session_id=None,
            agent_name="personal_stylist",
            intent="personal_styling",
            autonomy_level=int(AutonomyLevel.ADVISORY),
            status="SUCCESS",
            latency_ms=latency_ms,
            prompt_tokens=0,
            completion_tokens=0,
            tool_calls_json=json.dumps(["list_wardrobe_items", "list_wardrobe_outfits", "search_purchasable_products"]),
            error_message=None,
            created_at=now,
        )
    )
    await session.flush()

    session.add(
        StylistRecommendationModel(
            id=rec_id,
            customer_id=customer.id,
            trace_id=trace_id,
            prompt=payload.prompt.strip(),
            occasion=occasion,
            formality=formality,
            budget_max_paise=budget_paise,
            clarification_note=clarification,
            outfits_json=json.dumps([o.model_dump() for o in outfits]),
            created_at=now,
        )
    )
    await session.flush()

    for o in outfits:
        session.add(
            StylistOutfitRecordModel(
                id=o.outfit_id,
                recommendation_id=rec_id,
                customer_id=customer.id,
                name=o.name,
                occasion=o.occasion_suitability,
                outfit_json=json.dumps(o.model_dump()),
                created_at=now,
            )
        )
    await session.commit()

    return StylistRecommendOut(
        recommendation_id=rec_id,
        trace_id=trace_id,
        occasion=occasion,
        formality_level=formality,
        clarification_note=clarification,
        assumptions=assumptions,
        wardrobe_items_considered=owned_total,
        outfits=outfits,
        created_at=now,
    )


async def list_stylist_history(
    session: AsyncSession, customer: Customer, *, limit: int = 10
) -> list[StylistRecommendOut]:
    rows = (
        await session.scalars(
            select(StylistRecommendationModel)
            .where(StylistRecommendationModel.customer_id == customer.id)
            .order_by(StylistRecommendationModel.created_at.desc())
            .limit(limit)
        )
    ).all()
    result: list[StylistRecommendOut] = []
    for r in rows:
        outfits = [StylistOutfitOut.model_validate(o) for o in json.loads(r.outfits_json or "[]")]
        result.append(
            StylistRecommendOut(
                recommendation_id=r.id,
                trace_id=r.trace_id or "",
                occasion=r.occasion,
                formality_level=r.formality,
                clarification_note=r.clarification_note,
                assumptions=[],
                wardrobe_items_considered=0,
                outfits=outfits,
                created_at=r.created_at,
            )
        )
    return result


async def save_stylist_outfit(
    session: AsyncSession, customer: Customer, outfit_id: str
) -> StylistSaveOutfitOut:
    rec = await session.scalar(
        select(StylistOutfitRecordModel).where(StylistOutfitRecordModel.id == outfit_id)
    )
    if rec is None:
        raise GatewayNotFoundError("Stylist outfit not found.")
    if rec.customer_id != customer.id:
        raise GatewayPermissionError("Cannot save another customer's stylist outfit.")

    if rec.saved_wardrobe_outfit_id:
        return StylistSaveOutfitOut(
            stylist_outfit_id=rec.id,
            wardrobe_outfit_id=rec.saved_wardrobe_outfit_id,
            name=rec.name,
            item_count=0,
        )

    outfit_data = StylistOutfitOut.model_validate(json.loads(rec.outfit_json))
    owned_ids: list[str] = []
    for slot in (outfit_data.top, outfit_data.bottom, outfit_data.footwear, outfit_data.outerwear, *outfit_data.accessories):
        if slot and slot.status == "OWNED" and slot.wardrobe_item_id:
            owned_ids.append(slot.wardrobe_item_id)

    if not owned_ids:
        raise WardrobeValidationError("Cannot save an outfit with zero owned wardrobe items.")

    saved = await create_wardrobe_outfit(
        session,
        customer,
        WardrobeOutfitCreateIn(
            name=outfit_data.name,
            occasion=outfit_data.occasion_suitability,
            notes=outfit_data.styling_explanation,
            wardrobe_item_ids=owned_ids,
        ),
    )
    rec.saved_wardrobe_outfit_id = saved.id
    await session.commit()
    return StylistSaveOutfitOut(
        stylist_outfit_id=rec.id,
        wardrobe_outfit_id=saved.id,
        name=saved.name,
        item_count=len(saved.items),
    )


async def generate_stylist_alternatives(
    session: AsyncSession, customer: Customer, outfit_id: str
) -> StylistRecommendOut:
    rec = await session.scalar(
        select(StylistOutfitRecordModel).where(StylistOutfitRecordModel.id == outfit_id)
    )
    if rec is None:
        raise GatewayNotFoundError("Stylist outfit not found.")
    if rec.customer_id != customer.id:
        raise GatewayPermissionError("Cannot request alternatives for another customer's outfit.")

    parent = await session.scalar(
        select(StylistRecommendationModel).where(StylistRecommendationModel.id == rec.recommendation_id)
    )
    prompt = parent.prompt if parent else f"Alternative outfit for {rec.occasion}"
    budget_inr = (parent.budget_max_paise // 100) if (parent and parent.budget_max_paise) else None
    return await generate_stylist_recommendations(
        session,
        customer,
        StylistRecommendIn(
            prompt=prompt,
            occasion=rec.occasion,
            budget_max_inr=budget_inr,
        ),
        variant_offset=1,
    )
