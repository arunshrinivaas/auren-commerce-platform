"""Fit Intelligence + Premium Custom Fit integration service (Milestone 13.4).

Security boundary:
- Encrypted measurements are decrypted ONLY inside deterministic `fit_service.recommend_fit`.
- Raw or encrypted measurements are NEVER included in LLM prompts, traces, logs, or API outputs.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.intelligence.contracts import AutonomyLevel
from app.commerce.intelligence.gateway import (
    GatewayNotFoundError,
    GatewayPermissionError,
    TaskGateway,
)
from app.commerce.intelligence.registry import build_default_registry
from app.commerce.models import (
    AgentExecutionTraceModel,
    Customer,
    CustomerConsent,
    CustomerMeasurementProfile,
    Product,
    ProductConfiguration,
)
from app.commerce.schemas.fit import FitRecommendationIn
from app.commerce.schemas.fit_intelligence import (
    CustomConfigCreateIn,
    CustomConfigOut,
    CustomFitEligibilityOut,
    FitIntelligenceRecommendIn,
    FitIntelligenceRecommendOut,
    FitProfileStatusOut,
)
from app.commerce.schemas.form import FormConfigurationCreateIn
from app.commerce.services.fit_service import (
    FitConsentRequiredError,
    FitGuideNotFoundError,
    get_product_fit_guide,
    recommend_fit,
)
from app.commerce.services.form_service import (
    create_form_configuration,
    get_form_options_for_product,
)


class FitIntelligenceError(Exception):
    """Base Fit Intelligence error."""


async def get_fit_profile_status(
    session: AsyncSession, customer: Customer
) -> FitProfileStatusOut:
    consent = await session.scalar(
        select(CustomerConsent).where(
            CustomerConsent.customer_id == customer.id,
            CustomerConsent.consent_type == "MEASUREMENT_STORAGE",
            CustomerConsent.granted.is_(True),
            CustomerConsent.revoked_at.is_(None),
        )
    )
    profiles = (
        await session.scalars(
            select(CustomerMeasurementProfile)
            .where(
                CustomerMeasurementProfile.customer_id == customer.id,
                CustomerMeasurementProfile.is_active.is_(True),
            )
            .order_by(CustomerMeasurementProfile.updated_at.desc())
        )
    ).all()

    has_consent = consent is not None
    has_prof = len(profiles) > 0
    if not has_prof:
        status_str = "NO_PROFILE"
    elif not has_consent:
        status_str = "CONSENT_REQUIRED"
    else:
        status_str = "ACTIVE_CONSENTED"

    return FitProfileStatusOut(
        has_active_profile=has_prof,
        profile_count=len(profiles),
        measurement_storage_consent=has_consent,
        status=status_str,  # type: ignore[arg-type]
        last_updated_at=profiles[0].updated_at if profiles else None,
    )


async def recommend_fit_intelligence(
    session: AsyncSession,
    customer: Customer,
    payload: FitIntelligenceRecommendIn,
) -> FitIntelligenceRecommendOut:
    t0 = time.monotonic()
    registry = build_default_registry()
    gateway = TaskGateway(registry)
    context = await gateway.build_context(session, customer=customer)
    cap = gateway.authorize_agent(context, "fit_intelligence")
    gateway.authorize_autonomy(context, cap, AutonomyLevel.ADVISORY)
    gateway.authorize_tool(context, cap, "get_fit_guide")
    gateway.authorize_tool(context, cap, "recommend_fit")

    prod = None
    if payload.product_id:
        prod = await session.scalar(
            select(Product)
            .options(selectinload(Product.category), selectinload(Product.variants))
            .where(Product.id == payload.product_id, Product.is_active.is_(True))
        )
    elif payload.product_slug:
        prod = await session.scalar(
            select(Product)
            .options(selectinload(Product.category), selectinload(Product.variants))
            .where(Product.slug == payload.product_slug, Product.is_active.is_(True))
        )
    if prod is None:
        raise GatewayNotFoundError("Product not found.")

    prof_status = await get_fit_profile_status(session, customer)
    custom_eligible = prod.fulfillment_mode in ("MADE_TO_ORDER", "ATELIER_BESPOKE")
    cat_name = prod.category.name if prod.category else "Catalogue"

    fit_in = FitRecommendationIn(
        chest_cm=payload.chest_cm,
        waist_cm=payload.waist_cm,
        hip_cm=payload.hip_cm,
        shoulder_cm=payload.shoulder_cm,
        sleeve_cm=payload.sleeve_cm,
        inseam_cm=payload.inseam_cm,
        foot_length_cm=payload.foot_length_cm,
        use_saved_profile=(payload.use_saved_profile and prof_status.status == "ACTIVE_CONSENTED"),
    )

    warnings: list[str] = []
    rec_size: str | None = None
    alt_size: str | None = None
    confidence = "INSUFFICIENT_DATA"
    explanation = "Select a size manually using the product sizing guide."
    used_saved = False

    try:
        guide = await get_product_fit_guide(session, prod.slug)
        rec = await recommend_fit(session, prod.slug, fit_in, customer=customer)
        rec_size = rec.recommended_size
        alt_size = rec.alternative_size
        confidence = rec.confidence
        explanation = re.sub(r"\s*\(\d+(?:\.\d+)?\s*cm\)", "", rec.explanation)
        used_saved = rec.used_saved_profile
        if rec.unavailable_ideal_size:
            warnings.append(
                f"Ideal size {rec.unavailable_ideal_size} is currently out of stock."
            )
        if rec.missing_measurements and prof_status.status != "ACTIVE_CONSENTED":
            warnings.append(
                "Add a consented measurement profile or enter measurements manually for a personalised size."
            )
        variant_avail = bool(
            rec_size and (guide.is_coming_soon or rec_size in guide.in_stock_sizes)
        )
    except FitConsentRequiredError:
        variant_avail = False
        warnings.append("Active MEASUREMENT_STORAGE consent is required to use saved measurements.")
    except FitGuideNotFoundError:
        variant_avail = False
        warnings.append("Sizing chart is not available for this item.")

    trace_id = str(uuid.uuid4())
    latency_ms = int((time.monotonic() - t0) * 1000)
    # Trace logs ONLY derived non-sensitive metadata — NEVER raw measurements
    session.add(
        AgentExecutionTraceModel(
            id=trace_id,
            task_id=str(uuid.uuid4()),
            customer_id=customer.id,
            session_id=None,
            agent_name="fit_intelligence",
            intent="fit_intelligence",
            autonomy_level=int(AutonomyLevel.ADVISORY),
            status="SUCCESS",
            latency_ms=latency_ms,
            prompt_tokens=0,
            completion_tokens=0,
            tool_calls_json=json.dumps(["get_fit_guide", "recommend_fit"]),
            error_message=None,
            created_at=datetime.now(timezone.utc),
        )
    )
    await session.commit()

    return FitIntelligenceRecommendOut(
        product_id=prod.id,
        product_slug=prod.slug,
        product_name=prod.name,
        category_name=cat_name,
        recommended_size=rec_size,
        variant_available=variant_avail,
        fit_preference=payload.fit_preference,
        fit_confidence=confidence,  # type: ignore[arg-type]
        explanation=explanation,
        alternative_size=alt_size,
        fit_warnings=warnings,
        custom_fit_eligible=custom_eligible,
        measurement_profile_status=prof_status.status,
        used_saved_profile=used_saved,
        trace_id=trace_id,
    )


async def get_custom_fit_eligibility(
    session: AsyncSession, product_id: str
) -> CustomFitEligibilityOut:
    prod = await session.scalar(
        select(Product).where(Product.id == product_id, Product.is_active.is_(True))
    )
    if prod is None:
        raise GatewayNotFoundError("Product not found.")

    eligible = prod.fulfillment_mode in ("MADE_TO_ORDER", "ATELIER_BESPOKE")
    options_dict = None
    if eligible:
        try:
            opts = await get_form_options_for_product(session, prod.slug)
            options_dict = opts.model_dump()
        except Exception:
            eligible = False

    reason = (
        "Eligible for AUREN Form Custom Fit configuration."
        if eligible
        else "This piece is offered in Ready-to-Wear sizing only."
    )
    return CustomFitEligibilityOut(
        product_id=prod.id,
        product_slug=prod.slug,
        product_name=prod.name,
        custom_fit_eligible=eligible,
        fulfillment_mode=prod.fulfillment_mode,
        reason=reason,
        form_options=options_dict,
    )


async def create_saved_custom_configuration(
    session: AsyncSession,
    customer: Customer,
    payload: CustomConfigCreateIn,
) -> CustomConfigOut:
    if not payload.confirm_configuration:
        raise FitIntelligenceError("Explicit customer confirmation is required to save a custom configuration.")

    preview_in = FormConfigurationCreateIn(
        product_slug=payload.product_slug,
        pattern_id=payload.base_pattern_id,
        fabric_id=payload.fabric_id,
        option_ids=payload.selected_option_ids,
        measurement_profile_id=payload.measurement_profile_id,
    )
    created = await create_form_configuration(session, preview_in, customer=customer)
    prod = await session.scalar(select(Product).where(Product.id == created.product_id))
    return CustomConfigOut(
        id=created.id,
        product_id=created.product_id,
        product_slug=payload.product_slug,
        product_name=prod.name if prod else payload.product_slug,
        status=created.status,
        computed_unit_price_paise=created.computed_unit_price_paise,
        currency="INR",
        selected_options=created.selected_options,
        price_breakdown=created.price_breakdown,
        created_at=created.created_at,
    )


async def list_saved_custom_configurations(
    session: AsyncSession, customer: Customer
) -> list[CustomConfigOut]:
    rows = (
        await session.scalars(
            select(ProductConfiguration)
            .where(
                ProductConfiguration.customer_id == customer.id,
                ProductConfiguration.status != "DELETED",
            )
            .order_by(ProductConfiguration.created_at.desc())
        )
    ).all()
    if not rows:
        return []
    prod_ids = [r.product_id for r in rows]
    prods = (await session.scalars(select(Product).where(Product.id.in_(prod_ids)))).all()
    by_id = {p.id: p for p in prods}

    return [
        CustomConfigOut(
            id=r.id,
            product_id=r.product_id,
            product_slug=by_id[r.product_id].slug if r.product_id in by_id else "",
            product_name=by_id[r.product_id].name if r.product_id in by_id else "Custom Configuration",
            status=r.status,
            computed_unit_price_paise=r.computed_unit_price_paise,
            currency="INR",
            selected_options=json.loads(r.selected_options_json or "{}"),
            price_breakdown=json.loads(r.price_breakdown_json or "{}"),
            created_at=r.created_at,
        )
        for r in rows
    ]


async def delete_saved_custom_configuration(
    session: AsyncSession, customer: Customer, configuration_id: str
) -> None:
    row = await session.scalar(
        select(ProductConfiguration).where(
            ProductConfiguration.id == configuration_id,
            ProductConfiguration.status != "DELETED",
        )
    )
    if row is None:
        raise GatewayNotFoundError("Custom configuration not found.")
    if row.customer_id != customer.id:
        raise GatewayPermissionError("Access denied: configuration belongs to another customer.")
    row.status = "DELETED"
    row.updated_at = datetime.now(timezone.utc)
    await session.commit()
