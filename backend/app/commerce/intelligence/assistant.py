"""Unified AUREN Assistant Orchestrator (Milestone 14.2)."""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.intelligence.care import (
    CareConsentRequiredError,
    ask_care_question,
    create_care_reminder,
    parse_verified_product_care,
)
from app.commerce.intelligence.contracts import AutonomyLevel
from app.commerce.intelligence.fit_intel import recommend_fit_intelligence
from app.commerce.intelligence.gateway import (
    GatewayError,
    GatewayPermissionError,
    GatewayTimeoutError,
    TaskGateway,
)
from app.commerce.intelligence.observability import log_intelligence_event
from app.commerce.intelligence.registry import build_default_registry
from app.commerce.intelligence.stylist import (
    generate_stylist_recommendations,
    save_stylist_outfit,
)
from app.commerce.intelligence.visualizer import generate_outfit_visualization
from app.commerce.models import AgentExecutionTraceModel, Customer, Product
from app.commerce.rag.safety import detect_unsafe_intent, sanitize_untrusted_text
from app.commerce.rag.tools import (
    ProductSlugArgs,
    SearchProductsArgs,
    tool_get_product_fit_guidance,
    tool_search_products,
)
from app.commerce.schemas.care import CareAskIn, CareReminderCreateIn
from app.commerce.schemas.fit_intelligence import FitIntelligenceRecommendIn
from app.commerce.schemas.stylist import StylistRecommendIn
from app.commerce.schemas.visualizer import VisualizerGenerateIn
from app.commerce.services.commerce_intelligence_service import (
    complete_look_intelligence,
    discover_commerce_products,
    get_post_purchase_insights,
)
from app.commerce.intelligence.workflows import create_workflow
from app.commerce.schemas.workflow import WorkflowCreateIn, WorkflowOut
from app.commerce.services.personalisation_service import get_personalised_recommendations
from app.commerce.services.wardrobe_service import WardrobeValidationError

_FIT_RE = re.compile(r"\b(fit|size|sizing|wear|tight|loose|measurements?)\b", re.I)
_CARE_RE = re.compile(
    r"\b(care|wash|washing|maintain|maintenance|iron|steam|dry\s*clean|stain|bleach)\b",
    re.I,
)
_WARDROBE_STYLE_RE = re.compile(
    r"\b(outfit|style|wardrobe|dinner|occasion|complete\s+this\s+look|pair|match|already\s+own)\b",
    re.I,
)
_VISUALIZE_RE = re.compile(r"\b(visuali[sz]e|preview\s+look|render\s+outfit)\b", re.I)
_COMPARE_RE = re.compile(r"\b(compare|versus|vs\.?|difference|alternative)\b", re.I)
_SAVE_OUTFIT_RE = re.compile(r"\b(save\s+(this\s+)?outfit|bookmark\s+outfit)\b", re.I)
_REMINDER_RE = re.compile(
    r"\b(set|create|schedule|add)\s+(a\s+)?(care\s+)?reminder\b", re.I
)
_PERSONALISE_RE = re.compile(
    r"\b(usually\s+wear|usual\s+budget|saved\s+products|preferences|for\s+me|recommend\s+something)\b",
    re.I,
)
_REPLENISH_RE = re.compile(r"\b(replenish|grooming|skincare|refill)\b", re.I)
_ALT_RE = re.compile(r"\b(alternative|more\s+affordable|cheaper|similar\s+to)\b", re.I)
_WORKFLOW_LIST_RE = re.compile(r"\b(shopping\s+list)\b", re.I)
_WORKFLOW_PLAN_OUTFITS_RE = re.compile(
    r"\b(create|prepare|plan)\s+(three|five|\d+)\s+outfits\b", re.I
)
_BUDGET_RE = re.compile(r"(?:under|below|max|within)\s*[₹rs.\s]*([0-9][0-9,]{2,6})", re.I)


class AssistantTurnIn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=1000)


class AssistantContextIn(BaseModel):
    page_context: Literal[
        "shop",
        "pdp",
        "wishlist",
        "wardrobe",
        "visualizer",
        "cart",
        "orders",
        "account",
    ] = "shop"
    product_id: str | None = None
    product_slug: str | None = None
    order_item_id: str | None = None
    wishlist_product_ids: list[str] = Field(default_factory=list, max_length=20)
    cart_product_ids: list[str] = Field(default_factory=list, max_length=20)


class AssistantChatIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=1500)
    session_id: str | None = Field(default=None, max_length=64)
    context: AssistantContextIn = Field(default_factory=AssistantContextIn)
    history: list[AssistantTurnIn] = Field(default_factory=list, max_length=10)
    idempotency_key: str | None = Field(default=None, max_length=128)


class AssistantProductCardOut(BaseModel):
    product_id: str
    slug: str
    name: str
    subtitle: str = ""
    category_name: str = ""
    price_paise: int
    currency: str = "INR"
    primary_image_path: str | None = None
    recommended_size: str | None = None


class AssistantPendingActionOut(BaseModel):
    proposal_id: str
    payload_hash: str
    action_type: Literal["SAVE_OUTFIT", "CREATE_CARE_REMINDER"]
    summary: str
    details: dict[str, Any] = Field(default_factory=dict)


class AssistantChatOut(BaseModel):
    session_id: str
    answer: str
    specialists_used: list[str] = Field(default_factory=list)
    products: list[AssistantProductCardOut] = Field(default_factory=list)
    visualization_image_url: str | None = None
    pending_action: AssistantPendingActionOut | None = None
    warnings: list[str] = Field(default_factory=list)
    refused: bool = False
    workflow: WorkflowOut | None = None
    trace_id: str


class AssistantConfirmIn(BaseModel):
    proposal_id: str
    expected_payload_hash: str
    decision: Literal["APPROVED", "REJECTED"]


class AssistantConfirmOut(BaseModel):
    proposal_id: str
    status: str
    message: str


def _extract_budget_inr(text: str) -> int | None:
    m = _BUDGET_RE.search(text)
    if not m:
        return None
    try:
        return int(m.group(1).replace(",", ""))
    except ValueError:
        return None


async def run_unified_assistant(
    session: AsyncSession,
    *,
    customer: Customer | None,
    payload: AssistantChatIn,
    timeout_override_seconds: float | None = None,
) -> AssistantChatOut:
    t0 = time.monotonic()
    session_id = payload.session_id or str(uuid.uuid4())
    trace_id = str(uuid.uuid4())
    registry = build_default_registry()
    gateway = TaskGateway(registry)
    gw_context = await gateway.build_context(
        session, customer=customer, session_id=session_id
    )

    unsafe = detect_unsafe_intent(payload.message)
    if unsafe:
        return AssistantChatOut(
            session_id=session_id,
            answer=unsafe,
            refused=True,
            trace_id=trace_id,
        )

    msg = payload.message.strip()
    ctx = payload.context
    # Combine recent user turns for follow-up continuity
    prior_user_text = " ".join(
        t.content for t in payload.history[-4:] if t.role == "user"
    )
    combined_q = f"{prior_user_text} {msg}".strip() if prior_user_text else msg

    wants_fit = bool(_FIT_RE.search(msg)) or (
        ctx.page_context == "pdp" and "size" in combined_q.lower()
    )
    wants_care = bool(_CARE_RE.search(msg)) or (
        ctx.page_context == "orders" and not _REMINDER_RE.search(msg)
    )
    wants_style = bool(_WARDROBE_STYLE_RE.search(msg)) or ctx.page_context in (
        "wardrobe",
        "wishlist",
    )
    wants_viz = bool(_VISUALIZE_RE.search(msg))
    wants_save_outfit = bool(_SAVE_OUTFIT_RE.search(msg))
    wants_reminder = bool(_REMINDER_RE.search(msg))
    wants_compare = bool(_COMPARE_RE.search(msg))
    wants_personalise = bool(_PERSONALISE_RE.search(msg))
    wants_replenish = bool(_REPLENISH_RE.search(msg))
    wants_alternatives = bool(_ALT_RE.search(msg))
    wants_wf_list = bool(_WORKFLOW_LIST_RE.search(msg))
    wants_wf_outfits = bool(_WORKFLOW_PLAN_OUTFITS_RE.search(msg))
    workflow_out: WorkflowOut | None = None

    specialists_used: list[str] = []
    answer_parts: list[str] = []
    products_out: list[AssistantProductCardOut] = []
    seen_product_ids: set[str] = set()
    warnings: list[str] = []
    viz_url: str | None = None
    pending_action: AssistantPendingActionOut | None = None

    # Resolve anchor product if slug or id provided
    anchor_prod: Product | None = None
    if ctx.product_id:
        anchor_prod = await session.scalar(
            select(Product).where(Product.id == ctx.product_id)
        )
    elif ctx.product_slug:
        anchor_prod = await session.scalar(
            select(Product).where(Product.slug == ctx.product_slug)
        )

    deadline = timeout_override_seconds or 12.0

    # Create trace row up-front so any confirmation proposals satisfy trace_id FK
    trace_row = AgentExecutionTraceModel(
        id=trace_id,
        task_id=str(uuid.uuid4()),
        customer_id=customer.id if customer else None,
        session_id=session_id,
        agent_name="auren_intelligence_orchestrator",
        intent="unified_assistant",
        autonomy_level=int(AutonomyLevel.ADVISORY),
        status="RUNNING",
        latency_ms=0,
        prompt_tokens=0,
        completion_tokens=0,
        tool_calls_json="[]",
        error_message=None,
        created_at=datetime.now(timezone.utc),
    )
    session.add(trace_row)
    await session.flush()

    def _add_card(card: AssistantProductCardOut) -> None:
        if card.product_id not in seen_product_ids:
            seen_product_ids.add(card.product_id)
            products_out.append(card)

    # 1. Fit Intelligence
    if wants_fit and anchor_prod is not None:
        specialists_used.append("fit_intelligence")
        try:
            if customer is not None:
                fit_res = await gateway.run_with_deadline(
                    recommend_fit_intelligence(
                        session,
                        customer,
                        FitIntelligenceRecommendIn(
                            product_id=anchor_prod.id,
                            product_slug=anchor_prod.slug,
                            fit_preference="REGULAR",
                            use_saved_profile=True,
                        ),
                    ),
                    deadline,
                )
                size_label = fit_res.recommended_size or "See size chart"
                answer_parts.append(
                    f"Fit guidance for {anchor_prod.name}: Recommended size {size_label} ({fit_res.fit_confidence}). {fit_res.explanation}"
                )
            else:
                fit_guide = await gateway.run_with_deadline(
                    tool_get_product_fit_guidance(
                        session, ProductSlugArgs(slug=anchor_prod.slug)
                    ),
                    deadline,
                )
                if fit_guide:
                    answer_parts.append(
                        f"Sizing for {fit_guide['product_name']}: {fit_guide.get('fit_classification') or 'Regular'} cut. Sign in with a measurement profile for a personalised size recommendation."
                    )
        except (GatewayTimeoutError, GatewayError, Exception) as exc:
            await session.rollback()
            warnings.append(f"Fit guidance unavailable: {exc}")

    # 2. Post-Purchase Care
    if wants_care and anchor_prod is not None:
        specialists_used.append("post_purchase_care")
        try:
            if customer is not None:
                care_res = await gateway.run_with_deadline(
                    ask_care_question(
                        session,
                        customer,
                        CareAskIn(
                            product_id=anchor_prod.id,
                            order_item_id=ctx.order_item_id,
                            question=msg,
                        ),
                    ),
                    deadline,
                )
                answer_parts.append(care_res.answer)
            else:
                care_spec = parse_verified_product_care(anchor_prod)
                answer_parts.append(
                    care_spec.raw_fabric_and_care or care_spec.fallback_guidance
                )
        except (GatewayTimeoutError, GatewayError, Exception) as exc:
            await session.rollback()
            warnings.append(f"Care specialist unavailable: {exc}")

    # 3. Personal Stylist (Wardrobe-first / Complete the Look)
    stylist_outfit_id: str | None = None
    if wants_style:
        specialists_used.append("personal_stylist")
        budget_inr = _extract_budget_inr(combined_q)
        try:
            if customer is not None:
                sty = await gateway.run_with_deadline(
                    generate_stylist_recommendations(
                        session,
                        customer,
                        StylistRecommendIn(
                            prompt=msg,
                            budget_max_inr=budget_inr,
                        ),
                    ),
                    deadline,
                )
                if sty.outfits:
                    top_outfit = sty.outfits[0]
                    stylist_outfit_id = top_outfit.outfit_id
                    answer_parts.append(
                        f"Styling suggestion — {top_outfit.name}: {top_outfit.styling_explanation}"
                    )
                    for rec in top_outfit.recommended_products[:4]:
                        _add_card(
                            AssistantProductCardOut(
                                product_id=rec.product_id,
                                slug=rec.slug,
                                name=sanitize_untrusted_text(rec.name),
                                category_name=rec.category_name,
                                price_paise=rec.price_paise,
                                currency=rec.currency,
                                primary_image_path=rec.primary_image_path,
                                recommended_size=rec.recommended_size,
                            )
                        )
            else:
                cards, _ = await tool_search_products(
                    session, SearchProductsArgs(query=msg, limit=4)
                )
                for c in cards:
                    _add_card(
                        AssistantProductCardOut(
                            product_id=c.product_id,
                            slug=c.slug,
                            name=sanitize_untrusted_text(c.name),
                            subtitle=sanitize_untrusted_text(c.subtitle),
                            category_name=c.category_name,
                            price_paise=c.price_paise,
                            currency=c.currency,
                            primary_image_path=c.primary_image_path,
                        )
                    )
                if cards:
                    answer_parts.append(
                        f"Here are {len(cards)} purchasable AUREN pieces matched to your request. Sign in to include your Digital Wardrobe."
                    )
        except (GatewayTimeoutError, GatewayError, Exception) as exc:
            await session.rollback()
            warnings.append(f"Personal Stylist unavailable: {exc}")

    # 4. Outfit Visualizer
    if wants_viz:
        specialists_used.append("outfit_visualizer")
        if customer is None:
            warnings.append("Sign in to generate and save outfit visualisations.")
        else:
            try:
                p_ids = [p.product_id for p in products_out[:3]]
                if anchor_prod and anchor_prod.id not in p_ids:
                    p_ids.insert(0, anchor_prod.id)
                viz = await gateway.run_with_deadline(
                    generate_outfit_visualization(
                        session,
                        customer,
                        VisualizerGenerateIn(
                            title="AUREN Assistant Look",
                            stylist_outfit_id=stylist_outfit_id,
                            product_ids=p_ids[:4],
                            scene="Warm Stone Studio",
                            visual_style="Editorial Minimal",
                        ),
                    ),
                    deadline,
                )
                viz_url = viz.generated_image_url
                answer_parts.append(f"Prepared outfit visualisation: {viz.disclosure}")
            except (GatewayTimeoutError, GatewayError, Exception) as exc:
                await session.rollback()
                warnings.append(f"Outfit Visualizer unavailable: {exc}")

    # 5. Personalisation Engine routing
    if wants_personalise and customer is not None:
        specialists_used.append("personalisation_engine")
        try:
            pers_res = await gateway.run_with_deadline(
                get_personalised_recommendations(
                    session,
                    customer,
                    context_category=None,
                    context_product_id=anchor_prod.id if anchor_prod else None,
                    limit=4,
                ),
                deadline,
            )
            for item in pers_res.items:
                _add_card(
                    AssistantProductCardOut(
                        product_id=item.product_id,
                        slug=item.slug,
                        name=sanitize_untrusted_text(item.name),
                        subtitle=sanitize_untrusted_text(item.subtitle),
                        category_name=item.category_name,
                        price_paise=item.price_paise,
                        currency=item.currency,
                        primary_image_path=item.primary_image_path,
                    )
                )
            if pers_res.items:
                top = pers_res.items[0]
                if top.explicit_reasons:
                    answer_parts.append(
                        f"Based on your explicit preferences ({'; '.join(top.explicit_reasons)}), I recommend {top.name}."
                    )
                elif top.inferred_reasons:
                    answer_parts.append(
                        f"Based on your saved & browsing signals ({'; '.join(top.inferred_reasons)}), I recommend {top.name}."
                    )
                else:
                    answer_parts.append(
                        f"Here are {len(pers_res.items)} curated AUREN pieces tailored for you."
                    )
        except (GatewayTimeoutError, GatewayError, Exception) as exc:
            await session.rollback()
            warnings.append(f"Personalisation unavailable: {exc}")

    # 5b. Commerce Intelligence: Replenishment, Alternatives & Complete the Look
    if wants_replenish and customer is not None:
        specialists_used.append("commerce_intelligence")
        try:
            ppi = await gateway.run_with_deadline(
                get_post_purchase_insights(session, customer), deadline
            )
            if ppi.replenishment_candidates:
                names = ", ".join(r.name for r in ppi.replenishment_candidates)
                answer_parts.append(
                    f"Verified Rituals items eligible for replenishment: {names}."
                )
            else:
                answer_parts.append(
                    "You have no consumable Rituals items due for replenishment in your order history."
                )
        except (GatewayTimeoutError, GatewayError, Exception) as exc:
            await session.rollback()
            warnings.append(f"Replenishment check unavailable: {exc}")

    if wants_alternatives and anchor_prod is not None:
        specialists_used.append("commerce_intelligence")
        try:
            budget_inr = _extract_budget_inr(combined_q)
            alt_res = await gateway.run_with_deadline(
                discover_commerce_products(
                    session,
                    customer,
                    mode="alternatives",
                    anchor_product_id=anchor_prod.id,
                    max_price_inr=budget_inr,
                    limit=4,
                ),
                deadline,
            )
            for item in alt_res.items:
                _add_card(
                    AssistantProductCardOut(
                        product_id=item.product_id,
                        slug=item.slug,
                        name=sanitize_untrusted_text(item.name),
                        subtitle=sanitize_untrusted_text(item.subtitle),
                        category_name=item.category_name,
                        price_paise=item.price_paise,
                        currency=item.currency,
                        primary_image_path=item.primary_image_path,
                    )
                )
            if alt_res.items:
                answer_parts.append(
                    f"Found {len(alt_res.items)} available alternatives to {anchor_prod.name}."
                )
        except (GatewayTimeoutError, GatewayError, Exception) as exc:
            await session.rollback()
            warnings.append(f"Alternatives unavailable: {exc}")
    elif wants_style and anchor_prod is not None and not products_out:
        specialists_used.append("commerce_intelligence")
        try:
            budget_inr = _extract_budget_inr(combined_q)
            look_res = await gateway.run_with_deadline(
                complete_look_intelligence(
                    session,
                    customer,
                    anchor_product_id=anchor_prod.id,
                    max_price_inr=budget_inr,
                    limit=3,
                ),
                deadline,
            )
            for item in look_res.items:
                _add_card(
                    AssistantProductCardOut(
                        product_id=item.product_id,
                        slug=item.slug,
                        name=sanitize_untrusted_text(item.name),
                        subtitle=sanitize_untrusted_text(item.subtitle),
                        category_name=item.category_name,
                        price_paise=item.price_paise,
                        currency=item.currency,
                        primary_image_path=item.primary_image_path,
                    )
                )
            if look_res.items:
                answer_parts.append(
                    f"Here are {len(look_res.items)} complementary pieces for {anchor_prod.name}."
                )
        except (GatewayTimeoutError, GatewayError, Exception) as exc:
            await session.rollback()
            warnings.append(f"Outfit completion unavailable: {exc}")

    # 5c. Multi-step Workflow Planning (Milestone 14.5)
    if (wants_wf_list or wants_wf_outfits) and customer is not None:
        specialists_used.append("commerce_workflows")
        try:
            wf_type = "SHOPPING_LIST" if wants_wf_list else "OUTFIT_PLANNING"
            budget_inr = _extract_budget_inr(combined_q)
            workflow_out = await create_workflow(
                session,
                customer,
                WorkflowCreateIn(
                    workflow_type=wf_type,
                    goal_prompt=msg,
                    budget_max_inr=budget_inr,
                ),
            )
            answer_parts.append(workflow_out.plan_summary)
        except Exception as exc:
            await session.rollback()
            warnings.append(f"Workflow planning unavailable: {exc}")

    # 6. Discovery / Comparison fallback when no specialist produced product results or discovery asked
    if wants_compare or not specialists_used or (
        not products_out and not wants_fit and not wants_care
    ):
        specialists_used.append("discovery_advisor")
        budget_inr = _extract_budget_inr(combined_q)
        try:
            cards, _ = await gateway.run_with_deadline(
                tool_search_products(
                    session,
                    SearchProductsArgs(
                        query=msg,
                        max_price_inr=budget_inr,
                        limit=4,
                    ),
                ),
                deadline,
            )
            for c in cards:
                if not c.is_coming_soon and c.in_stock:
                    _add_card(
                        AssistantProductCardOut(
                            product_id=c.product_id,
                            slug=c.slug,
                            name=sanitize_untrusted_text(c.name),
                            subtitle=sanitize_untrusted_text(c.subtitle),
                            category_name=c.category_name,
                            price_paise=c.price_paise,
                            currency=c.currency,
                            primary_image_path=c.primary_image_path,
                        )
                    )
            if products_out and not answer_parts:
                names = ", ".join(p.name for p in products_out[:3])
                answer_parts.append(
                    f"Found {len(products_out)} available AUREN pieces: {names}."
                )
        except (GatewayTimeoutError, GatewayError, Exception) as exc:
            await session.rollback()
            warnings.append(f"Discovery unavailable: {exc}")

    # 6. Approval-required actions (NEVER mutate without explicit confirmation)
    if (wants_save_outfit or wants_reminder) and customer is not None:
        if wants_reminder and anchor_prod is not None:
            action_payload = {
                "action_type": "CREATE_CARE_REMINDER",
                "product_id": anchor_prod.id,
                "product_name": anchor_prod.name,
                "order_item_id": ctx.order_item_id,
                "title": f"Care check: {anchor_prod.name}",
                "scheduled_for": (
                    datetime.now(timezone.utc) + timedelta(days=7)
                ).isoformat(),
                "timezone": "Asia/Kolkata",
            }
            prop = await gateway.create_proposal(
                session,
                trace_id=trace_id,
                customer_id=customer.id,
                action_type="CREATE_CARE_REMINDER",
                autonomy_level=AutonomyLevel.PREPARED_ACTION,
                payload=action_payload,
                idempotency_key=payload.idempotency_key
                or f"care-prop-{trace_id}",
            )
            pending_action = AssistantPendingActionOut(
                proposal_id=prop.proposal_id,
                payload_hash=prop.payload_hash,
                action_type="CREATE_CARE_REMINDER",
                summary=f"Schedule a care reminder for {anchor_prod.name} (requires CARE_REMINDERS consent).",
                details=action_payload,
            )
            answer_parts.append(
                "Please confirm below if you would like me to schedule this care reminder."
            )
        elif wants_save_outfit and stylist_outfit_id:
            action_payload = {
                "action_type": "SAVE_OUTFIT",
                "stylist_outfit_id": stylist_outfit_id,
            }
            prop = await gateway.create_proposal(
                session,
                trace_id=trace_id,
                customer_id=customer.id,
                action_type="SAVE_OUTFIT",
                autonomy_level=AutonomyLevel.PREPARED_ACTION,
                payload=action_payload,
                idempotency_key=payload.idempotency_key
                or f"outfit-prop-{trace_id}",
            )
            pending_action = AssistantPendingActionOut(
                proposal_id=prop.proposal_id,
                payload_hash=prop.payload_hash,
                action_type="SAVE_OUTFIT",
                summary="Save the recommended outfit to your Digital Wardrobe.",
                details=action_payload,
            )
            answer_parts.append(
                "Please confirm below to save this outfit to your Digital Wardrobe."
            )

    if not answer_parts:
        answer_parts.append(
            "I couldn't find verified AUREN catalogue or care records matching that exact request. Try asking about sizing, styling, care instructions, or specific garments."
        )

    latency_ms = int((time.monotonic() - t0) * 1000)
    final_status = "PARTIAL_SUCCESS" if warnings else "SUCCESS"
    final_autonomy = int(
        AutonomyLevel.PREPARED_ACTION if pending_action else AutonomyLevel.ADVISORY
    )
    existing_trace = await session.get(AgentExecutionTraceModel, trace_id)
    if existing_trace is not None:
        existing_trace.autonomy_level = final_autonomy
        existing_trace.status = final_status
        existing_trace.latency_ms = latency_ms
        existing_trace.tool_calls_json = json.dumps(list(dict.fromkeys(specialists_used)))
        existing_trace.error_message = "; ".join(warnings) if warnings else None
    else:
        session.add(
            AgentExecutionTraceModel(
                id=trace_id,
                task_id=str(uuid.uuid4()),
                customer_id=customer.id if customer else None,
                session_id=session_id,
                agent_name="auren_intelligence_orchestrator",
                intent="unified_assistant",
                autonomy_level=final_autonomy,
                status=final_status,
                latency_ms=latency_ms,
                prompt_tokens=0,
                completion_tokens=0,
                tool_calls_json=json.dumps(list(dict.fromkeys(specialists_used))),
                error_message="; ".join(warnings) if warnings else None,
                created_at=datetime.now(timezone.utc),
            )
        )
    await session.commit()

    log_intelligence_event(
        "unified_assistant_turn",
        correlation_id=trace_id,
        agent_name="auren_intelligence_orchestrator",
        status=final_status,
        latency_ms=latency_ms,
        workflow_id=workflow_out.id if workflow_out else None,
        response_mode="DETERMINISTIC",
        error_reason="; ".join(warnings) if warnings else None,
    )

    return AssistantChatOut(
        session_id=session_id,
        answer=" ".join(answer_parts),
        specialists_used=list(dict.fromkeys(specialists_used)),
        products=products_out,
        visualization_image_url=viz_url,
        pending_action=pending_action,
        warnings=warnings,
        refused=False,
        workflow=workflow_out,
        trace_id=trace_id,
    )


async def confirm_assistant_action(
    session: AsyncSession,
    *,
    customer: Customer,
    payload: AssistantConfirmIn,
) -> AssistantConfirmOut:
    registry = build_default_registry()
    gateway = TaskGateway(registry)
    prop, appr = await gateway.record_approval(
        session,
        proposal_id=payload.proposal_id,
        customer_id=customer.id,
        decision=payload.decision,
        expected_payload_hash=payload.expected_payload_hash,
    )
    if appr.decision != "APPROVED":
        return AssistantConfirmOut(
            proposal_id=prop.proposal_id,
            status="REJECTED",
            message="Action cancelled as requested.",
        )

    if prop.action_type == "SAVE_OUTFIT":
        outfit_id = str(prop.payload.get("stylist_outfit_id", ""))
        try:
            await save_stylist_outfit(session, customer, outfit_id)
        except WardrobeValidationError as exc:
            raise GatewayError(str(exc)) from exc
        return AssistantConfirmOut(
            proposal_id=prop.proposal_id,
            status="EXECUTED",
            message="Outfit saved to your Digital Wardrobe.",
        )

    if prop.action_type == "CREATE_CARE_REMINDER":
        try:
            rem = await create_care_reminder(
                session,
                customer,
                CareReminderCreateIn(
                    product_id=str(prop.payload["product_id"]),
                    order_item_id=prop.payload.get("order_item_id"),
                    title=str(prop.payload["title"]),
                    scheduled_for=datetime.fromisoformat(
                        str(prop.payload["scheduled_for"])
                    ),
                    timezone=str(prop.payload.get("timezone", "Asia/Kolkata")),
                    idempotency_key=f"prop-{prop.proposal_id}",
                ),
            )
            return AssistantConfirmOut(
                proposal_id=prop.proposal_id,
                status="EXECUTED",
                message=f"Care reminder scheduled: {rem.title}.",
            )
        except CareConsentRequiredError as exc:
            raise GatewayPermissionError(str(exc)) from exc

    raise GatewayError(f"Unsupported action type: {prop.action_type}")
