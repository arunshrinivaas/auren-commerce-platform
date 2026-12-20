"""Post-Purchase Care Agent & Verified Care Service (Milestone 13.5)."""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Protocol
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from google.adk.agents import Agent as AdkAgent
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
    CareHistoryModel,
    CareReminderModel,
    Customer,
    CustomerConsent,
    Order,
    OrderItem,
    Product,
)
from app.commerce.schemas.care import (
    CareAskIn,
    CareAskOut,
    CareHistoryOut,
    CareOrderItemOut,
    CareOrderSummaryOut,
    CareReminderCreateIn,
    CareReminderOut,
    CareReminderUpdateIn,
    ProductCareOut,
)


class CareValidationError(ValueError):
    """Invalid care or reminder request."""


class CareConsentRequiredError(PermissionError):
    """Active CARE_REMINDERS consent is required."""


class NotificationProviderError(RuntimeError):
    """Raised when a notification provider fails to schedule or deliver."""


class NotificationProvider(Protocol):
    async def schedule_reminder(self, reminder: CareReminderModel) -> str:
        """Schedule reminder delivery; return status ('SCHEDULED' or 'SENT')."""


class LocalQueuedNotificationProvider:
    """Default local notification provider recording scheduled reminders without unsolicited sends."""

    async def schedule_reminder(self, reminder: CareReminderModel) -> str:
        return "SCHEDULED"


_DEFAULT_NOTIFICATION_PROVIDER: NotificationProvider = LocalQueuedNotificationProvider()

_FALLBACK_CARE_GUIDANCE = (
    "Verified manufacturer care instructions are unavailable for this piece. "
    "Please follow the garment's physical care label."
)


def build_post_purchase_care_adk_agent() -> AdkAgent:
    """Define the Google ADK Post-Purchase Care specialist agent."""
    return AdkAgent(
        name="auren_post_purchase_care",
        model="gemini-2.5-flash",
        description="Advisory post-purchase garment care specialist grounded in verified AUREN care specifications.",
        instruction=(
            "You are AUREN's Post-Purchase Care Specialist. Answer garment care questions "
            "strictly from verified product-care records. Never invent washing temperatures, "
            "stain treatments, or manufacturer instructions when data is missing."
        ),
    )


def parse_verified_product_care(
    product: Product, variant_label: str | None = None
) -> ProductCareOut:
    """Extract structured care fields strictly from verified product.fabric_and_care."""
    raw = (product.fabric_and_care or "").strip()
    is_proposed = (
        not raw
        or product.approval_status != "APPROVED"
        or raw.lower().startswith("proposed spec")
        or "pending" in raw.lower()
    )

    if is_proposed:
        return ProductCareOut(
            product_id=product.id,
            product_slug=product.slug,
            product_name=product.name,
            variant_label=variant_label,
            raw_fabric_and_care=raw,
            source_reference="No verified manufacturer or brand care record",
            verification_status="UNVERIFIED",
            has_verified_care=False,
            fallback_guidance=_FALLBACK_CARE_GUIDANCE,
        )

    lower = raw.lower()
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", raw) if s.strip()]
    composition = sentences[0].rstrip(".") if sentences else None

    washing_method: str | None = None
    max_temp: str | None = None
    drying_method: str | None = None
    ironing_temp: str | None = None
    dry_clean: str | None = None
    bleaching: str | None = None
    stain_guidance: str | None = None
    warnings: list[str] = []

    if "dry clean only" in lower:
        dry_clean = "Dry clean only."
        washing_method = "Do not machine or hand wash — dry clean only."
        warnings.append("Dry clean only; do not immerse in water.")
    elif "spot clean or dry clean" in lower:
        dry_clean = "Spot clean or dry clean."
        washing_method = "Spot clean or dry clean."
        stain_guidance = "Spot clean gently as specified on the brand care specification."
    elif "dry clean" in lower:
        dry_clean = "Dry clean recommended."

    if "machine wash" in lower:
        washing_method = "Gentle machine wash" if "gentle" in lower else "Machine wash"
    elif "hand wash" in lower:
        washing_method = "Hand wash"
    elif "wash sparingly" in lower:
        washing_method = "Wash sparingly"
        warnings.append("Wash sparingly to preserve fabric character.")
    elif "wash cold" in lower:
        washing_method = "Wash cold"
    elif "wipe with a dry soft cloth" in lower:
        washing_method = "Wipe with a dry soft cloth (do not wash)."
        warnings.append("Leather care: keep away from water; wipe with a dry soft cloth.")

    if "30°c" in lower or "30 c" in lower:
        max_temp = "30°C"
    elif "cold" in lower:
        max_temp = "Cold water"

    if "line dry" in lower:
        drying_method = "Line dry"
    elif "dry flat" in lower:
        drying_method = "Dry flat"

    if "steam" in lower:
        ironing_temp = "Steam to finish"

    if "bleach" in lower:
        bleaching = "Do not bleach" if "do not bleach" in lower else raw

    if "inside out" in lower:
        warnings.append("Wash inside out.")

    return ProductCareOut(
        product_id=product.id,
        product_slug=product.slug,
        product_name=product.name,
        variant_label=variant_label,
        fabric_composition=composition,
        washing_method=washing_method,
        max_washing_temp=max_temp,
        bleaching_restrictions=bleaching,
        drying_method=drying_method,
        ironing_temperature=ironing_temp,
        dry_cleaning_instructions=dry_clean,
        storage_recommendations=None,
        special_care_warnings=warnings,
        stain_treatment_guidance=stain_guidance,
        raw_fabric_and_care=raw,
        source_reference=f"AUREN Brand Care Spec ({product.sku_prefix})",
        verification_status="BRAND_VERIFIED",
        has_verified_care=True,
        fallback_guidance="Follow the verified care instructions above and refer to the physical garment label for any unlisted treatments.",
    )


def _to_utc(dt: datetime, tz_name: str) -> datetime:
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise CareValidationError(f"Unsupported timezone: {tz_name}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=tz)
    return dt.astimezone(timezone.utc)


def _primary_image(product: Product | None) -> str | None:
    if not product or not product.images:
        return None
    primary = next((img for img in product.images if img.is_primary), product.images[0])
    return primary.image_path


async def list_customer_care_orders(
    session: AsyncSession, customer: Customer
) -> list[CareOrderSummaryOut]:
    orders = (
        await session.scalars(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.order),
            )
            .where(Order.customer_id == customer.id)
            .order_by(Order.created_at.desc())
        )
    ).all()

    prod_ids = {
        item.product_id
        for order in orders
        for item in order.items
        if item.product_id
    }
    prod_map: dict[str, Product] = {}
    if prod_ids:
        prods = (
            await session.scalars(
                select(Product)
                .options(selectinload(Product.images))
                .where(Product.id.in_(prod_ids))
            )
        ).all()
        prod_map = {p.id: p for p in prods}

    result: list[CareOrderSummaryOut] = []
    for o in orders:
        items_out: list[CareOrderItemOut] = []
        for it in o.items:
            prod = prod_map.get(it.product_id) if it.product_id else None
            items_out.append(
                CareOrderItemOut(
                    order_item_id=it.id,
                    order_id=o.id,
                    order_number=o.order_number,
                    order_status=o.status,
                    ordered_at=o.created_at,
                    product_id=it.product_id,
                    product_slug=prod.slug if prod else None,
                    product_name=it.product_name,
                    variant_label=it.variant_label,
                    sku=it.sku,
                    quantity=it.quantity,
                    primary_image_path=_primary_image(prod),
                )
            )
        result.append(
            CareOrderSummaryOut(
                order_id=o.id,
                order_number=o.order_number,
                status=o.status,
                created_at=o.created_at,
                items=items_out,
            )
        )
    return result


async def get_customer_order_items(
    session: AsyncSession, customer: Customer, order_id: str
) -> list[CareOrderItemOut]:
    order = await session.scalar(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.id == order_id, Order.customer_id == customer.id)
    )
    if order is None:
        raise GatewayNotFoundError("Order not found.")

    prod_ids = {it.product_id for it in order.items if it.product_id}
    prod_map: dict[str, Product] = {}
    if prod_ids:
        prods = (
            await session.scalars(
                select(Product)
                .options(selectinload(Product.images))
                .where(Product.id.in_(prod_ids))
            )
        ).all()
        prod_map = {p.id: p for p in prods}

    return [
        CareOrderItemOut(
            order_item_id=it.id,
            order_id=order.id,
            order_number=order.order_number,
            order_status=order.status,
            ordered_at=order.created_at,
            product_id=it.product_id,
            product_slug=prod_map[it.product_id].slug if it.product_id in prod_map else None,
            product_name=it.product_name,
            variant_label=it.variant_label,
            sku=it.sku,
            quantity=it.quantity,
            primary_image_path=_primary_image(prod_map.get(it.product_id)) if it.product_id else None,
        )
        for it in order.items
    ]


async def _verify_order_item_ownership(
    session: AsyncSession, customer: Customer, order_item_id: str
) -> tuple[OrderItem, Order]:
    row = (
        await session.execute(
            select(OrderItem, Order)
            .join(Order, OrderItem.order_id == Order.id)
            .where(OrderItem.id == order_item_id, Order.customer_id == customer.id)
        )
    ).first()
    if row is None:
        raise GatewayNotFoundError("Purchased order item not found for this customer.")
    return row[0], row[1]


async def get_product_care_details(
    session: AsyncSession,
    customer: Customer,
    product_id: str,
    order_item_id: str | None = None,
    record_history: bool = True,
) -> ProductCareOut:
    variant_label: str | None = None
    order_id: str | None = None
    if order_item_id:
        oi, order = await _verify_order_item_ownership(session, customer, order_item_id)
        variant_label = oi.variant_label
        order_id = order.id
        if oi.product_id and oi.product_id != product_id:
            raise CareValidationError("Order item does not match the requested product.")

    prod = await session.scalar(select(Product).where(Product.id == product_id))
    if prod is None:
        raise GatewayNotFoundError("Product not found.")

    care = parse_verified_product_care(prod, variant_label=variant_label)
    if record_history:
        session.add(
            CareHistoryModel(
                id=str(uuid.uuid4()),
                customer_id=customer.id,
                order_id=order_id,
                order_item_id=order_item_id,
                product_id=prod.id,
                product_slug=prod.slug,
                product_name=prod.name,
                interaction_type="VIEWED_CARE",
                question=None,
                answer_summary=care.raw_fabric_and_care or care.fallback_guidance,
                verification_status=care.verification_status,
                source_reference=care.source_reference,
                trace_id=None,
                created_at=datetime.now(timezone.utc),
            )
        )
        await session.commit()
    return care


def _compose_verified_care_answer(care: ProductCareOut, question: str) -> str:
    if not care.has_verified_care:
        return (
            f"Verified care instructions are currently unavailable for {care.product_name} "
            f"(status: {care.verification_status}). {care.fallback_guidance}"
        )

    q = question.lower()
    parts: list[str] = [f"Verified care for {care.product_name} ({care.source_reference}):"]

    if "stain" in q or "spot" in q:
        if care.stain_treatment_guidance:
            parts.append(care.stain_treatment_guidance)
        else:
            parts.append(
                "No verified stain-treatment protocol is recorded for this garment. "
                "Please follow the physical care label or consult a specialist cleaner."
            )
    elif "bleach" in q:
        if care.bleaching_restrictions:
            parts.append(f"Bleaching: {care.bleaching_restrictions}.")
        else:
            parts.append(
                "No verified bleaching instruction is recorded; avoid bleaching unless permitted on the physical care label."
            )
    elif "iron" in q or "steam" in q:
        if care.ironing_temperature:
            parts.append(f"Ironing / Steaming: {care.ironing_temperature}.")
        else:
            parts.append(
                "No verified ironing temperature is recorded. Please check the physical care label before applying heat."
            )
    elif "dry" in q and "dry clean" not in q:
        if care.drying_method:
            parts.append(f"Drying: {care.drying_method}.")
        elif care.dry_cleaning_instructions:
            parts.append(f"Cleaning: {care.dry_cleaning_instructions}.")
        else:
            parts.append(
                "No specific drying method is recorded. Follow the physical care label."
            )
    elif "stor" in q:
        parts.append(
            "No garment-specific storage specification is recorded; refer to the physical care label for long-term storage."
        )
    else:
        if care.fabric_composition:
            parts.append(f"Material: {care.fabric_composition}.")
        if care.washing_method:
            parts.append(f"Washing: {care.washing_method}.")
        if care.max_washing_temp:
            parts.append(f"Max temperature: {care.max_washing_temp}.")
        if care.drying_method:
            parts.append(f"Drying: {care.drying_method}.")
        if care.dry_cleaning_instructions:
            parts.append(f"Dry cleaning: {care.dry_cleaning_instructions}.")
        if care.ironing_temperature:
            parts.append(f"Finishing: {care.ironing_temperature}.")

    return " ".join(parts)


async def ask_care_question(
    session: AsyncSession, customer: Customer, payload: CareAskIn
) -> CareAskOut:
    t0 = time.monotonic()
    registry = build_default_registry()
    gateway = TaskGateway(registry)
    context = await gateway.build_context(session, customer=customer)
    cap = gateway.authorize_agent(context, "post_purchase_care")
    gateway.authorize_autonomy(context, cap, AutonomyLevel.ADVISORY)
    gateway.authorize_tool(context, cap, "get_product_care")
    gateway.authorize_tool(context, cap, "answer_care_question")

    order_id: str | None = None
    variant_label: str | None = None
    target_product_id = payload.product_id

    if payload.order_item_id:
        oi, order = await _verify_order_item_ownership(
            session, customer, payload.order_item_id
        )
        order_id = order.id
        variant_label = oi.variant_label
        if target_product_id and oi.product_id and target_product_id != oi.product_id:
            raise CareValidationError("Order item does not match product_id.")
        target_product_id = target_product_id or oi.product_id

    if not target_product_id:
        raise CareValidationError("Either product_id or order_item_id must be provided.")

    prod = await session.scalar(select(Product).where(Product.id == target_product_id))
    if prod is None:
        raise GatewayNotFoundError("Product not found.")

    care = parse_verified_product_care(prod, variant_label=variant_label)
    answer = _compose_verified_care_answer(care, payload.question)

    trace_id = str(uuid.uuid4())
    latency_ms = int((time.monotonic() - t0) * 1000)
    session.add(
        AgentExecutionTraceModel(
            id=trace_id,
            task_id=str(uuid.uuid4()),
            customer_id=customer.id,
            session_id=None,
            agent_name="post_purchase_care",
            intent="post_purchase_care",
            autonomy_level=int(AutonomyLevel.ADVISORY),
            status="SUCCESS",
            latency_ms=latency_ms,
            prompt_tokens=0,
            completion_tokens=0,
            tool_calls_json=json.dumps(["get_product_care", "answer_care_question"]),
            error_message=None,
            created_at=datetime.now(timezone.utc),
        )
    )
    session.add(
        CareHistoryModel(
            id=str(uuid.uuid4()),
            customer_id=customer.id,
            order_id=order_id,
            order_item_id=payload.order_item_id,
            product_id=prod.id,
            product_slug=prod.slug,
            product_name=prod.name,
            interaction_type="ASKED_QUESTION",
            question=payload.question,
            answer_summary=answer,
            verification_status=care.verification_status,
            source_reference=care.source_reference,
            trace_id=trace_id,
            created_at=datetime.now(timezone.utc),
        )
    )
    await session.commit()

    return CareAskOut(
        answer=answer,
        product_id=prod.id,
        product_slug=prod.slug,
        product_name=prod.name,
        verification_status=care.verification_status,
        source_reference=care.source_reference,
        has_verified_care=care.has_verified_care,
        care_details=care,
        trace_id=trace_id,
    )


async def list_care_history(
    session: AsyncSession, customer: Customer
) -> list[CareHistoryOut]:
    rows = (
        await session.scalars(
            select(CareHistoryModel)
            .where(CareHistoryModel.customer_id == customer.id)
            .order_by(CareHistoryModel.created_at.desc())
            .limit(50)
        )
    ).all()
    return [
        CareHistoryOut(
            id=r.id,
            order_id=r.order_id,
            order_item_id=r.order_item_id,
            product_id=r.product_id,
            product_slug=r.product_slug,
            product_name=r.product_name,
            interaction_type=r.interaction_type,
            question=r.question,
            answer_summary=r.answer_summary,
            verification_status=r.verification_status,
            source_reference=r.source_reference,
            trace_id=r.trace_id,
            created_at=r.created_at,
        )
        for r in rows
    ]


async def _require_care_reminder_consent(session: AsyncSession, customer: Customer) -> None:
    consent = await session.scalar(
        select(CustomerConsent).where(
            CustomerConsent.customer_id == customer.id,
            CustomerConsent.consent_type == "CARE_REMINDERS",
            CustomerConsent.granted.is_(True),
            CustomerConsent.revoked_at.is_(None),
        )
    )
    if consent is None:
        raise CareConsentRequiredError(
            "Explicit CARE_REMINDERS consent is required before scheduling care reminders."
        )


def _to_reminder_out(r: CareReminderModel) -> CareReminderOut:
    return CareReminderOut(
        id=r.id,
        order_id=r.order_id,
        order_item_id=r.order_item_id,
        product_id=r.product_id,
        product_slug=r.product_slug,
        product_name=r.product_name,
        title=r.title,
        note=r.note,
        scheduled_at_utc=r.scheduled_at_utc,
        timezone=r.timezone,
        is_enabled=r.is_enabled,
        delivery_status=r.delivery_status,
        delivery_error=r.delivery_error,
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


async def list_care_reminders(
    session: AsyncSession, customer: Customer
) -> list[CareReminderOut]:
    rows = (
        await session.scalars(
            select(CareReminderModel)
            .where(CareReminderModel.customer_id == customer.id)
            .order_by(CareReminderModel.scheduled_at_utc.asc())
        )
    ).all()
    order_item_ids = [r.order_item_id for r in rows if r.order_item_id]
    returned_oi_ids: set[str] = set()
    if order_item_ids:
        oi_rows = (
            await session.scalars(
                select(OrderItem).where(OrderItem.id.in_(order_item_ids))
            )
        ).all()
        returned_oi_ids = {
            oi.id
            for oi in oi_rows
            if getattr(oi, "fulfilment_status", "PROCESSING")
            in ("CANCELLED", "RETURNED", "REFUNDED")
        }
    return [
        _to_reminder_out(r)
        for r in rows
        if not r.order_item_id or r.order_item_id not in returned_oi_ids
    ]


async def create_care_reminder(
    session: AsyncSession,
    customer: Customer,
    payload: CareReminderCreateIn,
    notification_provider: NotificationProvider | None = None,
) -> CareReminderOut:
    await _require_care_reminder_consent(session, customer)

    if payload.idempotency_key:
        existing = await session.scalar(
            select(CareReminderModel).where(
                CareReminderModel.customer_id == customer.id,
                CareReminderModel.idempotency_key == payload.idempotency_key,
            )
        )
        if existing is not None:
            return _to_reminder_out(existing)

    order_id: str | None = None
    if payload.order_item_id:
        oi, order = await _verify_order_item_ownership(
            session, customer, payload.order_item_id
        )
        order_id = order.id
        if oi.product_id and oi.product_id != payload.product_id:
            raise CareValidationError("Order item does not match product_id.")
        if getattr(oi, "fulfilment_status", "PROCESSING") in (
            "CANCELLED",
            "RETURNED",
            "REFUNDED",
        ) or order.status in ("CANCELLED", "RETURNED", "REFUNDED"):
            raise CareValidationError(
                "Care reminders cannot be created for cancelled, returned, or refunded items."
            )
    else:
        from app.commerce.models import WardrobeItem

        owned_wd = await session.scalar(
            select(WardrobeItem.id).where(
                WardrobeItem.customer_id == customer.id,
                WardrobeItem.product_id == payload.product_id,
                WardrobeItem.is_deleted.is_(False),
                WardrobeItem.ownership_status == "CONFIRMED",
            )
        )
        owned_oi = await session.scalar(
            select(OrderItem.id)
            .join(Order, OrderItem.order_id == Order.id)
            .where(
                Order.customer_id == customer.id,
                OrderItem.product_id == payload.product_id,
                OrderItem.fulfilment_status.notin_(("CANCELLED", "RETURNED", "REFUNDED")),
                Order.status.notin_(("CANCELLED", "RETURNED", "REFUNDED")),
            )
        )
        if not owned_wd and not owned_oi:
            raise CareValidationError(
                "Care reminders can only be created for products you own."
            )

    prod = await session.scalar(select(Product).where(Product.id == payload.product_id))
    if prod is None:
        raise GatewayNotFoundError("Product not found.")

    scheduled_utc = _to_utc(payload.scheduled_for, payload.timezone)
    now = datetime.now(timezone.utc)
    reminder = CareReminderModel(
        id=str(uuid.uuid4()),
        customer_id=customer.id,
        order_id=order_id,
        order_item_id=payload.order_item_id,
        product_id=prod.id,
        product_slug=prod.slug,
        product_name=prod.name,
        title=payload.title.strip(),
        note=payload.note.strip() if payload.note else None,
        scheduled_at_utc=scheduled_utc,
        timezone=payload.timezone,
        is_enabled=True,
        delivery_status="SCHEDULED",
        delivery_error=None,
        idempotency_key=payload.idempotency_key,
        created_at=now,
        updated_at=now,
    )

    provider = notification_provider or _DEFAULT_NOTIFICATION_PROVIDER
    try:
        reminder.delivery_status = await provider.schedule_reminder(reminder)
    except Exception as exc:
        reminder.delivery_status = "FAILED"
        reminder.delivery_error = str(exc)[:250]

    care = parse_verified_product_care(prod)
    session.add(reminder)
    session.add(
        CareHistoryModel(
            id=str(uuid.uuid4()),
            customer_id=customer.id,
            order_id=order_id,
            order_item_id=payload.order_item_id,
            product_id=prod.id,
            product_slug=prod.slug,
            product_name=prod.name,
            interaction_type="REMINDER_CREATED",
            question=None,
            answer_summary=f"Reminder scheduled: {reminder.title} ({reminder.delivery_status})",
            verification_status=care.verification_status,
            source_reference=care.source_reference,
            trace_id=None,
            created_at=now,
        )
    )
    await session.commit()
    await session.refresh(reminder)
    return _to_reminder_out(reminder)


async def update_care_reminder(
    session: AsyncSession,
    customer: Customer,
    reminder_id: str,
    payload: CareReminderUpdateIn,
) -> CareReminderOut:
    reminder = await session.scalar(
        select(CareReminderModel).where(
            CareReminderModel.id == reminder_id,
            CareReminderModel.customer_id == customer.id,
        )
    )
    if reminder is None:
        raise GatewayNotFoundError("Care reminder not found.")

    if payload.title is not None:
        reminder.title = payload.title.strip()
    if payload.note is not None:
        reminder.note = payload.note.strip() if payload.note else None
    if payload.timezone is not None:
        # Validate timezone
        _to_utc(datetime.now(timezone.utc), payload.timezone)
        reminder.timezone = payload.timezone
    if payload.scheduled_for is not None:
        reminder.scheduled_at_utc = _to_utc(payload.scheduled_for, reminder.timezone)
    if payload.is_enabled is not None:
        reminder.is_enabled = payload.is_enabled
        if not payload.is_enabled:
            reminder.delivery_status = "DISABLED"
        elif reminder.delivery_status == "DISABLED":
            reminder.delivery_status = "SCHEDULED"

    reminder.updated_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(reminder)
    return _to_reminder_out(reminder)


async def delete_care_reminder(
    session: AsyncSession, customer: Customer, reminder_id: str
) -> None:
    reminder = await session.scalar(
        select(CareReminderModel).where(
            CareReminderModel.id == reminder_id,
            CareReminderModel.customer_id == customer.id,
        )
    )
    if reminder is None:
        raise GatewayNotFoundError("Care reminder not found.")

    await session.delete(reminder)
    await session.commit()
