"""Authenticated internal recovery and verification APIs for RECON."""

import hmac
import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.database import get_commerce_db
from app.commerce.models import (
    CommerceOutboxEvent,
    Customer,
    InternalRecoveryRecord,
    Order,
    OrderItem,
    Product,
    ProductVariant,
)
from app.commerce.routers.deps import require_roles
from app.commerce.services.outbox_service import enqueue_outbox_event, route_recon_topic
from app.core.config import get_settings

router = APIRouter(prefix="/internal/recovery", tags=["internal-recovery"])


class ReconstructItemIn(BaseModel):
    variant_id: str = Field(..., min_length=1, max_length=64)
    quantity: int = Field(..., ge=1, le=50)
    unit_price_paise: int | None = Field(default=None, ge=0)
    line_total_paise: int | None = Field(default=None, ge=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)


class ReconstructOrderIn(BaseModel):
    merchant_reference: str = Field(..., min_length=3, max_length=64)
    provider_transaction_id: str = Field(..., min_length=3, max_length=128)
    payment_status: str
    currency: str = Field(default="INR", min_length=3, max_length=3)
    amount_paise: int = Field(..., ge=0)
    email: str = Field(default="recovery@auren.internal", min_length=3, max_length=255)
    shipping_method: str = Field(default="Standard", max_length=60)
    shipping_address: dict = Field(
        default_factory=lambda: {
            "recipient_name": "AUREN Customer",
            "line1": "Recovered Order Address",
            "city": "Bengaluru",
            "state": "KA",
            "postal_code": "560001",
            "country": "IN",
        }
    )
    items: list[ReconstructItemIn] = Field(..., min_length=1)
    external_request_id: str = Field(default="", max_length=128)
    correlation_id: str = Field(default="", max_length=128)


class ReleaseInventoryIn(BaseModel):
    merchant_reference: str = Field(..., min_length=3, max_length=64)
    variant_id: str = Field(..., min_length=1, max_length=64)
    quantity: int = Field(..., ge=1, le=50)
    external_request_id: str = Field(default="", max_length=128)
    correlation_id: str = Field(default="", max_length=128)


class RetryShipmentIn(BaseModel):
    merchant_reference: str = Field(..., min_length=3, max_length=64)
    external_request_id: str = Field(default="", max_length=128)
    correlation_id: str = Field(default="", max_length=128)


def _require_service_token(
    x_service_token: str | None = Header(default=None, alias="X-Service-Token"),
) -> str:
    expected = get_settings().recon_service_token
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="RECON_SERVICE_TOKEN is not configured on AUREN.",
        )
    if not x_service_token or not hmac.compare_digest(x_service_token.strip(), expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Service-Token.",
        )
    return "RECON"


def _require_idempotency_key(
    x_idempotency_key: str | None = Header(default=None, alias="X-Idempotency-Key"),
) -> str:
    key = (x_idempotency_key or "").strip()
    if not key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Idempotency-Key header is required for internal recovery mutations.",
        )
    return key


@router.post("/reconstruct-order")
async def reconstruct_order(
    payload: ReconstructOrderIn,
    request: Request,
    service_name: str = Depends(_require_service_token),
    idempotency_key: str = Depends(_require_idempotency_key),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict:
    # 1. Idempotency check
    existing_rec = await db.scalar(
        select(InternalRecoveryRecord).where(
            InternalRecoveryRecord.idempotency_key == idempotency_key
        )
    )
    if existing_rec:
        return json.loads(existing_rec.response_json)

    # 2. Verify payment outcome & currency
    if payload.payment_status.upper() not in ("SUCCEEDED", "PAID", "CAPTURED", "SIMULATED_PAID"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot reconstruct order without confirmed payment success.",
        )
    if payload.currency.upper() != "INR":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Unsupported currency '{payload.currency}'; AUREN requires INR.",
        )

    mref = payload.merchant_reference.strip().upper()
    existing_order = await db.scalar(
        select(Order).where(Order.order_number == mref).options(selectinload(Order.items))
    )
    if existing_order:
        resp = {
            "status": "ALREADY_EXISTS",
            "order_id": existing_order.id,
            "merchant_reference": existing_order.order_number,
            "total_paise": existing_order.total_paise,
            "requested_by_service": service_name,
            "idempotency_key": idempotency_key,
        }
        db.add(
            InternalRecoveryRecord(
                id=str(uuid.uuid4()),
                idempotency_key=idempotency_key,
                operation_type="RECONSTRUCT_ORDER",
                merchant_reference=mref,
                external_request_id=payload.external_request_id or idempotency_key,
                requested_by_service=service_name,
                status="COMPLETED",
                response_json=json.dumps(resp),
            )
        )
        await db.commit()
        return resp

    # 3. Validate order items & decrement inventory atomically
    subtotal_paise = 0
    order_items: list[OrderItem] = []
    for item_in in payload.items:
        row = (
            await db.execute(
                select(ProductVariant, Product)
                .join(Product, ProductVariant.product_id == Product.id)
                .where(ProductVariant.id == item_in.variant_id)
            )
        ).first()
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Variant '{item_in.variant_id}' not found.",
            )
        variant, product = row
        variant_sku = variant.sku
        if not variant.is_active or not product.is_active or product.approval_status != "APPROVED":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Variant '{variant_sku}' is not active or approved.",
            )
        if item_in.currency.upper() != "INR":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Item currency '{item_in.currency}' does not match INR.",
            )
        unit_price = (
            variant.price_override_paise
            if variant.price_override_paise is not None
            else product.price_paise
        )
        if item_in.unit_price_paise is not None and item_in.unit_price_paise != unit_price:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Unit price mismatch for '{variant_sku}': submitted {item_in.unit_price_paise} != authoritative {unit_price} paise.",
            )
        line_total = unit_price * item_in.quantity
        if item_in.line_total_paise is not None and item_in.line_total_paise != line_total:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Line total mismatch for '{variant_sku}': submitted {item_in.line_total_paise} != expected {line_total} paise.",
            )
        dec = await db.execute(
            update(ProductVariant)
            .where(
                ProductVariant.id == variant.id,
                ProductVariant.stock_quantity >= item_in.quantity,
            )
            .values(stock_quantity=ProductVariant.stock_quantity - item_in.quantity)
        )
        if dec.rowcount != 1:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Insufficient stock for variant '{variant_sku}'.",
            )
        subtotal_paise += line_total
        order_items.append(
            OrderItem(
                variant_id=variant.id,
                product_id=product.id,
                fulfillment_mode=product.fulfillment_mode,
                product_name=product.name,
                variant_label=f"{variant.color_name} / {variant.size}",
                sku=variant.sku,
                quantity=item_in.quantity,
                unit_price_paise=unit_price,
                line_total_paise=line_total,
            )
        )

    if payload.amount_paise > 0 and payload.amount_paise < subtotal_paise:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Payment amount {payload.amount_paise} paise is less than item subtotal {subtotal_paise} paise.",
        )
    total_paise = payload.amount_paise if payload.amount_paise > 0 else subtotal_paise
    shipping_paise = max(0, total_paise - subtotal_paise)
    order = Order(
        order_number=mref,
        customer_id=None,
        email=payload.email.strip().lower(),
        status="CONFIRMED",
        payment_status="SIMULATED_PAID",
        currency="INR",
        subtotal_paise=subtotal_paise,
        shipping_paise=shipping_paise,
        tax_paise=0,
        total_paise=total_paise,
        shipping_method=payload.shipping_method,
        shipping_address_json=json.dumps(payload.shipping_address),
        items=order_items,
    )
    db.add(order)
    await db.flush()

    corr_id = payload.correlation_id or getattr(request.state, "correlation_id", str(uuid.uuid4()))
    enqueue_outbox_event(
        db,
        event_type="order.created",
        aggregate_type="order",
        aggregate_id=order.id,
        merchant_reference=order.order_number,
        correlation_id=corr_id,
        payload_data={
            "provider_transaction_id": payload.provider_transaction_id,
            "merchant_reference": order.order_number,
            "order_id": order.id,
            "amount_paise": order.total_paise,
            "order_status": order.status,
            "reconstructed_by": service_name,
        },
    )

    resp = {
        "status": "RECONSTRUCTED",
        "order_id": order.id,
        "merchant_reference": order.order_number,
        "total_paise": order.total_paise,
        "requested_by_service": service_name,
        "idempotency_key": idempotency_key,
    }
    db.add(
        InternalRecoveryRecord(
            id=str(uuid.uuid4()),
            idempotency_key=idempotency_key,
            operation_type="RECONSTRUCT_ORDER",
            merchant_reference=mref,
            external_request_id=payload.external_request_id or idempotency_key,
            requested_by_service=service_name,
            status="COMPLETED",
            response_json=json.dumps(resp),
        )
    )
    await db.commit()
    return resp


@router.post("/release-inventory")
async def release_inventory(
    payload: ReleaseInventoryIn,
    request: Request,
    service_name: str = Depends(_require_service_token),
    idempotency_key: str = Depends(_require_idempotency_key),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict:
    existing_rec = await db.scalar(
        select(InternalRecoveryRecord).where(
            InternalRecoveryRecord.idempotency_key == idempotency_key
        )
    )
    if existing_rec:
        return json.loads(existing_rec.response_json)

    mref = payload.merchant_reference.strip().upper()
    confirmed_order = await db.scalar(
        select(Order).where(
            Order.order_number == mref,
            Order.status.in_(("CONFIRMED", "SHIPPED", "DELIVERED")),
        )
    )
    if confirmed_order:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot release inventory belonging to a confirmed order.",
        )

    res = await db.execute(
        update(ProductVariant)
        .where(ProductVariant.id == payload.variant_id)
        .values(stock_quantity=ProductVariant.stock_quantity + payload.quantity)
    )
    if res.rowcount != 1:
        raise HTTPException(status_code=404, detail="Variant not found for inventory release.")

    resp = {
        "status": "RELEASED",
        "merchant_reference": mref,
        "variant_id": payload.variant_id,
        "released_quantity": payload.quantity,
        "requested_by_service": service_name,
        "idempotency_key": idempotency_key,
    }
    corr_id = getattr(payload, "correlation_id", None) or getattr(
        request.state, "correlation_id", str(uuid.uuid4())
    )
    enqueue_outbox_event(
        db,
        event_type="inventory.released",
        aggregate_type="inventory",
        aggregate_id=payload.variant_id,
        merchant_reference=mref,
        correlation_id=corr_id,
        payload_data={
            "merchant_reference": mref,
            "variant_id": payload.variant_id,
            "released_quantity": payload.quantity,
            "currency": "INR",
            "status": "RELEASED",
            "requested_by_service": service_name,
            "idempotency_key": idempotency_key,
        },
    )
    db.add(
        InternalRecoveryRecord(
            id=str(uuid.uuid4()),
            idempotency_key=idempotency_key,
            operation_type="RELEASE_INVENTORY",
            merchant_reference=mref,
            external_request_id=payload.external_request_id or idempotency_key,
            requested_by_service=service_name,
            status="COMPLETED",
            response_json=json.dumps(resp),
        )
    )
    await db.commit()
    return resp


@router.post("/retry-shipment")
async def retry_shipment(
    payload: RetryShipmentIn,
    service_name: str = Depends(_require_service_token),
    idempotency_key: str = Depends(_require_idempotency_key),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict:
    existing_rec = await db.scalar(
        select(InternalRecoveryRecord).where(
            InternalRecoveryRecord.idempotency_key == idempotency_key
        )
    )
    if existing_rec:
        return json.loads(existing_rec.response_json)

    mref = payload.merchant_reference.strip().upper()
    order = await db.scalar(
        select(Order).where(Order.order_number == mref).options(selectinload(Order.items))
    )
    if not order:
        raise HTTPException(status_code=404, detail=f"Order '{mref}' not found.")
    if order.payment_status not in ("SIMULATED_PAID", "PAID"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot ship an unpaid order.",
        )

    failed_evt = await db.scalar(
        select(CommerceOutboxEvent).where(
            CommerceOutboxEvent.merchant_reference == mref,
            CommerceOutboxEvent.event_type == "shipment.creation_failed",
        )
    )
    if not failed_evt and order.status not in ("CONFIRMED", "PROCESSING"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No failed shipment state found for retry.",
        )

    if order.status in ("SHIPPED", "DELIVERED"):
        resp = {
            "status": "ALREADY_SHIPPED",
            "order_id": order.id,
            "merchant_reference": order.order_number,
            "order_status": order.status,
            "requested_by_service": service_name,
            "idempotency_key": idempotency_key,
        }
    else:
        now = datetime.now(timezone.utc)
        for item in order.items:
            item.fulfilment_status = "SHIPPED"
        order.status = "SHIPPED"
        order.updated_at = now
        resp = {
            "status": "SHIPMENT_RETRIED",
            "order_id": order.id,
            "merchant_reference": order.order_number,
            "order_status": order.status,
            "requested_by_service": service_name,
            "idempotency_key": idempotency_key,
        }
        corr_id = (payload.correlation_id or "").strip() or str(uuid.uuid4())
        enqueue_outbox_event(
            db,
            event_type="shipment.retried",
            aggregate_type="shipment",
            aggregate_id=order.id,
            merchant_reference=order.order_number,
            correlation_id=corr_id,
            payload_data={
                "merchant_reference": order.order_number,
                "order_id": order.id,
                "order_status": order.status,
                "currency": order.currency,
                "amount_paise": order.total_paise,
                "status": "RETRIED",
                "requested_by_service": service_name,
                "external_request_id": payload.external_request_id or idempotency_key,
            },
        )

    db.add(
        InternalRecoveryRecord(
            id=str(uuid.uuid4()),
            idempotency_key=idempotency_key,
            operation_type="RETRY_SHIPMENT",
            merchant_reference=mref,
            external_request_id=payload.external_request_id or idempotency_key,
            requested_by_service=service_name,
            status="COMPLETED",
            response_json=json.dumps(resp),
        )
    )
    await db.commit()
    return resp


@router.get("/verify/{merchant_reference}")
async def verify_order_state(
    merchant_reference: str,
    service_name: str = Depends(_require_service_token),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict:
    mref = merchant_reference.strip().upper()
    order = await db.scalar(
        select(Order).where(Order.order_number == mref).options(selectinload(Order.items))
    )
    if not order:
        return {
            "order_exists": False,
            "merchant_reference": mref,
            "verified_by_service": service_name,
        }
    return {
        "order_exists": True,
        "order_id": order.id,
        "merchant_reference": order.order_number,
        "order_status": order.status,
        "payment_status": order.payment_status,
        "currency": order.currency,
        "total_paise": order.total_paise,
        "fulfilment_statuses": [i.fulfilment_status for i in order.items],
        "verified_by_service": service_name,
    }


@router.get("/admin-status", tags=["internal-recovery"])
async def get_admin_recovery_status(
    _staff: Customer = Depends(require_roles("ADMIN", "CURATOR", "ATELIER_STAFF")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict:
    """Operational view of outbox event delivery and RECON-authorized recovery records."""
    status_rows = (
        await db.execute(
            select(CommerceOutboxEvent.status, func.count(CommerceOutboxEvent.event_id))
            .group_by(CommerceOutboxEvent.status)
        )
    ).all()
    outbox_summary = {row[0]: int(row[1]) for row in status_rows}

    recent_outbox = (
        await db.scalars(
            select(CommerceOutboxEvent)
            .order_by(CommerceOutboxEvent.created_at.desc())
            .limit(25)
        )
    ).all()

    recovery_rows = (
        await db.scalars(
            select(InternalRecoveryRecord)
            .order_by(InternalRecoveryRecord.created_at.desc())
            .limit(25)
        )
    ).all()

    mrefs = {r.merchant_reference for r in recovery_rows}
    orders_by_ref: dict[str, Order] = {}
    if mrefs:
        orders = (
            await db.scalars(
                select(Order).where(Order.order_number.in_(list(mrefs)))
            )
        ).all()
        orders_by_ref = {o.order_number: o for o in orders}

    return {
        "outbox_summary": outbox_summary,
        "recent_outbox_events": [
            {
                "id": e.event_id,
                "event_type": e.event_type,
                "merchant_reference": e.merchant_reference,
                "correlation_id": e.correlation_id,
                "topic": route_recon_topic(e.event_type),
                "status": e.status,
                "retry_count": e.retry_count,
                "last_error": e.last_error,
                "created_at": e.created_at.isoformat() if e.created_at else None,
                "published_at": e.published_at.isoformat() if e.published_at else None,
            }
            for e in recent_outbox
        ],
        "recovery_records": [
            {
                "id": r.id,
                "operation_type": r.operation_type,
                "merchant_reference": r.merchant_reference,
                "external_request_id": r.external_request_id,
                "requested_by_service": r.requested_by_service,
                "status": r.status,
                "order_status": orders_by_ref[r.merchant_reference].status
                if r.merchant_reference in orders_by_ref
                else None,
                "payment_status": orders_by_ref[r.merchant_reference].payment_status
                if r.merchant_reference in orders_by_ref
                else None,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in recovery_rows
        ],
    }
