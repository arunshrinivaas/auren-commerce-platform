"""Transactional mixed-cart checkout (RTW + Form/Bespoke) and order retrieval."""

import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    BespokeCommission,
    Cart,
    CartItem,
    CustomerMeasurementProfile,
    FormBasePattern,
    FormFabricMaterial,
    ManufacturingOrder,
    ManufacturingStageLog,
    Order,
    OrderItem,
    OrderMeasurementSnapshot,
    Product,
    ProductConfiguration,
    ProductVariant,
)
from app.commerce.schemas import (
    AddressSnapshotIn,
    CheckoutIn,
    OrderItemOut,
    OrderOut,
)
from app.commerce.schemas.order import OrderFulfilmentUpdateIn
from app.commerce.services.form_service import (
    FormConflictError,
    FormEntitlementError,
    FormValidationError,
    evaluate_configuration,
)
from app.commerce.services.outbox_service import enqueue_outbox_event
from app.commerce.services.pricing import CURRENCY, compute_shipping_paise
from app.core.config import get_settings
from app.core.encryption import MeasurementKeyRing, decrypt_measurements, encrypt_measurements

SIMULATED_PAYMENT_NOTICE = (
    "Simulated payment recorded for AUREN demonstration. "
    "No real payment gateway was charged."
)


class CheckoutError(Exception):
    """Raised when checkout validation fails."""


class InsufficientStockError(CheckoutError):
    """Raised when atomic stock or fabric decrement fails."""


class CheckoutConflictError(CheckoutError):
    """Raised on stale configuration, unconfirmed price change, or double checkout."""


class CheckoutEntitlementError(CheckoutError):
    """Raised when customer membership or consent is invalid at checkout."""


class OrderNotFoundError(Exception):
    """Raised when an order cannot be found."""


def _generate_order_number() -> str:
    year = datetime.now(timezone.utc).year
    suffix = secrets.token_hex(3).upper()
    return f"AUR-{year}-{suffix}"


def _generate_production_code() -> str:
    year = datetime.now(timezone.utc).year
    suffix = secrets.token_hex(3).upper()
    return f"MFG-{year}-{suffix}"


def generate_order_receipt_token(order_id: str, order_number: str) -> str:
    """Create an unguessable HMAC-SHA256 receipt token bound to an order."""
    secret = get_settings().jwt_secret_key.encode("utf-8")
    msg = f"order-receipt:{order_id}:{order_number}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def verify_order_receipt_token(order_id: str, order_number: str, token: str) -> bool:
    """Verify a guest or client order receipt token in constant time."""
    if not token or not token.strip():
        return False
    expected = generate_order_receipt_token(order_id, order_number)
    return hmac.compare_digest(expected, token.strip())


def serialize_order(
    order: Order,
    *,
    mfg_by_item_id: dict[str, ManufacturingOrder] | None = None,
    include_receipt_token: bool = False,
) -> OrderOut:
    """Convert an Order ORM instance into OrderOut."""
    shipping_addr = AddressSnapshotIn.model_validate_json(order.shipping_address_json)
    billing_addr = (
        AddressSnapshotIn.model_validate_json(order.billing_address_json)
        if order.billing_address_json
        else None
    )
    mfg_map = mfg_by_item_id or {}
    items_out: list[OrderItemOut] = []
    for i in order.items:
        mfg = mfg_map.get(i.id)
        item_status = getattr(i, "fulfilment_status", None) or "PROCESSING"
        is_eligible = (
            order.payment_status in ("PAID", "SIMULATED_PAID")
            and (item_status == "DELIVERED" or order.status == "DELIVERED")
            and item_status not in ("CANCELLED", "RETURNED", "REFUNDED")
            and order.status not in ("CANCELLED", "RETURNED", "REFUNDED")
        )
        items_out.append(
            OrderItemOut(
                id=i.id,
                variant_id=i.variant_id,
                configuration_id=i.configuration_id,
                fulfillment_mode=i.fulfillment_mode,
                fulfilment_status=item_status,
                delivered_at=getattr(i, "delivered_at", None),
                eligible_for_wardrobe=is_eligible,
                product_name=i.product_name,
                variant_label=i.variant_label,
                sku=i.sku,
                quantity=i.quantity,
                unit_price_paise=i.unit_price_paise,
                line_total_paise=i.line_total_paise,
                pricing_version=i.pricing_version,
                price_breakdown=(
                    json.loads(i.price_breakdown_json)
                    if i.price_breakdown_json
                    else None
                ),
                configuration_snapshot=(
                    json.loads(i.configuration_snapshot_json)
                    if i.configuration_snapshot_json
                    else None
                ),
                production_code=mfg.production_code if mfg else None,
                manufacturing_status=mfg.status if mfg else None,
            )
        )

    return OrderOut(
        id=order.id,
        order_number=order.order_number,
        email=order.email,
        status=order.status,
        payment_status=order.payment_status,
        is_simulated_payment=True,
        payment_notice=SIMULATED_PAYMENT_NOTICE,
        currency=order.currency,
        subtotal_paise=order.subtotal_paise,
        shipping_paise=order.shipping_paise,
        tax_paise=order.tax_paise,
        total_paise=order.total_paise,
        shipping_method=order.shipping_method,
        shipping_address=shipping_addr,
        billing_address=billing_addr,
        created_at=order.created_at,
        items=items_out,
        receipt_token=(
            generate_order_receipt_token(order.id, order.order_number)
            if include_receipt_token
            else None
        ),
    )


def _assert_demo_fault_allowed(settings, fault: str | None) -> None:
    if fault is None:
        return
    if settings.environment.lower() == "production" or not settings.demo_fault_injection_enabled:
        raise CheckoutError("Demo fault injection is disabled in this environment.")


async def place_order(
    session: AsyncSession,
    *,
    cart: Cart,
    payload: CheckoutIn,
    customer_id: str | None = None,
    correlation_id: str | None = None,
) -> OrderOut:
    """Execute an atomic, transactional mixed-cart checkout (RTW + Form/Bespoke)."""
    settings = get_settings()
    _assert_demo_fault_allowed(settings, payload.demo_fault)
    corr_id = correlation_id or str(uuid.uuid4())
    provider_txn_id = f"pay_auren_{secrets.token_hex(6)}"
    fault_outbox_events: list[dict] = []

    try:
        cart_items = (
            await session.scalars(
                select(CartItem)
                .where(CartItem.cart_id == cart.id)
                .order_by(CartItem.created_at.asc())
            )
        ).all()

        if not cart_items:
            raise CheckoutError("Your shopping bag is empty.")

        now = datetime.now(timezone.utc)
        subtotal_paise = 0
        order_items_to_create: list[OrderItem] = []
        pending_mfg: list[tuple[OrderItem, ProductConfiguration, dict, FormBasePattern, FormFabricMaterial]] = []

        if payload.demo_fault == "inventory_reservation_failed":
            fault_outbox_events.append(
                dict(
                    event_type="inventory.reservation_failed",
                    aggregate_type="inventory",
                    aggregate_id=cart_items[0].variant_id or cart_items[0].configuration_id or cart.id,
                    merchant_reference=f"AUR-INV-{secrets.token_hex(3).upper()}",
                    correlation_id=corr_id,
                    payload_data={
                        "cart_id": cart.id,
                        "currency": CURRENCY,
                        "status": "FAILED",
                        "failure_code": "INVENTORY_RESERVATION_FAILED",
                        "failure_reason": "Demo fault: inventory reservation failed",
                    },
                )
            )
            raise InsufficientStockError("Demo fault: insufficient inventory for reservation.")

        for ci in cart_items:
            if ci.variant_id is not None:
                row = (
                    await session.execute(
                        select(ProductVariant, Product)
                        .join(Product, ProductVariant.product_id == Product.id)
                        .where(ProductVariant.id == ci.variant_id)
                    )
                ).first()
                if row is None:
                    raise CheckoutError("A product variant in your bag no longer exists.")
                variant, product = row
                if (
                    not variant.is_active
                    or not product.is_active
                    or product.approval_status != "APPROVED"
                ):
                    raise CheckoutError(
                        f"{product.name} ({variant.color_name} / {variant.size}) is no longer available."
                    )

                decrement_stmt = (
                    update(ProductVariant)
                    .where(
                        ProductVariant.id == variant.id,
                        ProductVariant.is_active.is_(True),
                        ProductVariant.stock_quantity >= ci.quantity,
                    )
                    .values(stock_quantity=ProductVariant.stock_quantity - ci.quantity)
                )
                result = await session.execute(decrement_stmt)
                if result.rowcount != 1:
                    fault_outbox_args = dict(
                        event_type="inventory.reservation_failed",
                        aggregate_type="inventory",
                        aggregate_id=variant.id,
                        merchant_reference=f"AUR-INV-{secrets.token_hex(3).upper()}",
                        correlation_id=corr_id,
                        payload_data={
                            "variant_id": variant.id,
                            "sku": variant.sku,
                            "requested_quantity": ci.quantity,
                            "reason": "Insufficient variant stock",
                        },
                    )
                    raise InsufficientStockError(
                        f"Insufficient inventory for {product.name} ({variant.color_name} / {variant.size})."
                    )

                unit_price_paise = (
                    variant.price_override_paise
                    if variant.price_override_paise is not None
                    else product.price_paise
                )
                line_total_paise = unit_price_paise * ci.quantity
                subtotal_paise += line_total_paise

                order_items_to_create.append(
                    OrderItem(
                        variant_id=variant.id,
                        product_id=product.id,
                        configuration_id=None,
                        fulfillment_mode=product.fulfillment_mode,
                        product_name=product.name,
                        variant_label=f"{variant.color_name} / {variant.size}",
                        sku=variant.sku,
                        quantity=ci.quantity,
                        unit_price_paise=unit_price_paise,
                        line_total_paise=line_total_paise,
                    )
                )
            elif ci.configuration_id is not None:
                # Atomically claim ProductConfiguration to prevent double checkout
                claim_res = await session.execute(
                    update(ProductConfiguration)
                    .where(
                        ProductConfiguration.id == ci.configuration_id,
                        ProductConfiguration.status.in_(("DRAFT", "LOCKED_IN_CART")),
                    )
                    .values(status="CONVERTED_TO_ORDER", updated_at=now)
                )
                if claim_res.rowcount != 1:
                    raise CheckoutConflictError(
                        "CONFIG_STALE: Configuration has already been checked out or is no longer active."
                    )

                cfg = await session.scalar(
                    select(ProductConfiguration).where(
                        ProductConfiguration.id == ci.configuration_id
                    )
                )
                product = (
                    await session.scalar(
                        select(Product).where(
                            Product.id == cfg.product_id,
                            Product.is_active.is_(True),
                            Product.approval_status == "APPROVED",
                        )
                    )
                    if cfg
                    else None
                )
                if cfg is None or product is None or not cfg.base_pattern_id or not cfg.fabric_id:
                    raise CheckoutConflictError("CONFIG_STALE: Configured product is unavailable.")

                opts = json.loads(cfg.selected_options_json or "[]")
                try:
                    evaluated = await evaluate_configuration(
                        session,
                        product=product,
                        pattern_id=cfg.base_pattern_id,
                        fabric_id=cfg.fabric_id,
                        option_ids=[o["id"] for o in opts],
                        measurement_profile_id=cfg.measurement_profile_id,
                        commission_id=cfg.commission_id,
                        customer_id=customer_id,
                    )
                except FormEntitlementError as exc:
                    raise CheckoutEntitlementError(str(exc)) from exc
                except FormValidationError as exc:
                    raise CheckoutConflictError(f"CONFIG_STALE: {exc}") from exc
                except FormConflictError as exc:
                    raise InsufficientStockError(str(exc)) from exc

                # Stale configuration hash check (e.g. measurement_version or fabric_version changed)
                if evaluated["config_hash"] != cfg.config_hash:
                    raise CheckoutConflictError(
                        "CONFIG_STALE: Configuration parameters or measurement version changed since selection."
                    )

                live_price = evaluated["total_unit_price_paise"]
                if live_price != ci.unit_price_paise and not payload.confirm_reprice:
                    raise CheckoutConflictError(
                        f"PRICE_CHANGED: Price changed from {ci.unit_price_paise} to {live_price} paise. Confirm reprice to proceed."
                    )

                pattern: FormBasePattern = evaluated["pattern"]
                fabric: FormFabricMaterial = evaluated["fabric"]
                required_mm = pattern.fabric_consumption_mm * ci.quantity

                # Hard fabric reservation
                fab_res = await session.execute(
                    update(FormFabricMaterial)
                    .where(
                        FormFabricMaterial.id == fabric.id,
                        FormFabricMaterial.is_active.is_(True),
                        FormFabricMaterial.available_meters_mm >= required_mm,
                    )
                    .values(
                        available_meters_mm=FormFabricMaterial.available_meters_mm - required_mm,
                        reserved_meters_mm=FormFabricMaterial.reserved_meters_mm + required_mm,
                    )
                )
                if fab_res.rowcount != 1:
                    raise InsufficientStockError(
                        f"Insufficient fabric '{fabric.name}' for {product.name}."
                    )

                line_total_paise = live_price * ci.quantity
                subtotal_paise += line_total_paise

                snapshot = {
                    "product_slug": product.slug,
                    "pattern_code": pattern.pattern_code,
                    "pattern_version": pattern.pattern_version,
                    "fabric": {
                        "code": fabric.material_code,
                        "version": fabric.fabric_version,
                        "name": fabric.name,
                        "composition": fabric.composition,
                    },
                    "options": evaluated["selected_options"],
                    "commission_id": cfg.commission_id,
                    "approval_id": cfg.approval_id,
                    "config_hash": cfg.config_hash,
                }

                oi = OrderItem(
                    variant_id=None,
                    product_id=product.id,
                    configuration_id=cfg.id,
                    fulfillment_mode=product.fulfillment_mode,
                    pricing_version=cfg.pricing_version,
                    price_breakdown_json=json.dumps(evaluated["price_breakdown"]),
                    configuration_snapshot_json=json.dumps(snapshot),
                    product_name=product.name,
                    variant_label=f"{fabric.name} · {pattern.pattern_code}",
                    sku=f"{product.sku_prefix}-CFG-{cfg.id[:6].upper()}",
                    quantity=ci.quantity,
                    unit_price_paise=live_price,
                    line_total_paise=line_total_paise,
                )
                order_items_to_create.append(oi)
                pending_mfg.append((oi, cfg, snapshot, pattern, fabric))

        shipping_paise = compute_shipping_paise(subtotal_paise)
        tax_paise = 0
        total_paise = subtotal_paise + shipping_paise + tax_paise
        outbox_items = [
            {
                "variant_id": oi.variant_id,
                "sku": oi.sku,
                "quantity": oi.quantity,
                "unit_price_paise": oi.unit_price_paise,
                "line_total_paise": oi.line_total_paise,
                "currency": CURRENCY,
            }
            for oi in order_items_to_create
            if oi.variant_id is not None
        ]

        order_number = _generate_order_number()
        while (
            await session.scalar(select(Order.id).where(Order.order_number == order_number))
            is not None
        ):
            order_number = _generate_order_number()

        if not payload.simulate_payment or payload.demo_fault == "payment_failed":
            fault_outbox_events.extend(
                [
                    dict(
                        event_type="payment.initiated",
                        aggregate_type="payment",
                        aggregate_id=provider_txn_id,
                        merchant_reference=order_number,
                        correlation_id=corr_id,
                        payload_data={
                            "provider_transaction_id": provider_txn_id,
                            "payment_reference": provider_txn_id,
                            "merchant_reference": order_number,
                            "amount_paise": total_paise,
                            "currency": CURRENCY,
                            "status": "INITIATED",
                        },
                    ),
                    dict(
                        event_type="payment.failed",
                        aggregate_type="payment",
                        aggregate_id=provider_txn_id,
                        merchant_reference=order_number,
                        correlation_id=corr_id,
                        payload_data={
                            "provider_transaction_id": provider_txn_id,
                            "payment_reference": provider_txn_id,
                            "merchant_reference": order_number,
                            "amount_paise": total_paise,
                            "currency": CURRENCY,
                            "status": "FAILED",
                            "payment_status": "FAILED",
                            "failure_code": "PAYMENT_FAILED",
                            "failure_reason": "Simulated payment failure",
                        },
                    ),
                ]
            )
            raise CheckoutError("Simulated payment failed.")

        if payload.demo_fault == "payment_pending":
            fault_outbox_events.extend(
                [
                    dict(
                        event_type="payment.initiated",
                        aggregate_type="payment",
                        aggregate_id=provider_txn_id,
                        merchant_reference=order_number,
                        correlation_id=corr_id,
                        payload_data={
                            "provider_transaction_id": provider_txn_id,
                            "payment_reference": provider_txn_id,
                            "merchant_reference": order_number,
                            "amount_paise": total_paise,
                            "currency": CURRENCY,
                            "status": "INITIATED",
                        },
                    ),
                    dict(
                        event_type="payment.pending",
                        aggregate_type="payment",
                        aggregate_id=provider_txn_id,
                        merchant_reference=order_number,
                        correlation_id=corr_id,
                        payload_data={
                            "provider_transaction_id": provider_txn_id,
                            "payment_reference": provider_txn_id,
                            "merchant_reference": order_number,
                            "amount_paise": total_paise,
                            "currency": CURRENCY,
                            "status": "PENDING",
                            "payment_status": "PENDING",
                        },
                    ),
                ]
            )
            raise CheckoutError("Payment pending confirmation.")

        if payload.demo_fault == "order_creation_failed":
            fault_outbox_events.extend(
                [
                    dict(
                        event_type="payment.initiated",
                        aggregate_type="payment",
                        aggregate_id=provider_txn_id,
                        merchant_reference=order_number,
                        correlation_id=corr_id,
                        payload_data={
                            "provider_transaction_id": provider_txn_id,
                            "payment_reference": provider_txn_id,
                            "merchant_reference": order_number,
                            "amount_paise": total_paise,
                            "currency": CURRENCY,
                            "status": "INITIATED",
                        },
                    ),
                    dict(
                        event_type="payment.succeeded",
                        aggregate_type="payment",
                        aggregate_id=provider_txn_id,
                        merchant_reference=order_number,
                        correlation_id=corr_id,
                        payload_data={
                            "provider_transaction_id": provider_txn_id,
                            "payment_reference": provider_txn_id,
                            "merchant_reference": order_number,
                            "subtotal_paise": subtotal_paise,
                            "shipping_paise": shipping_paise,
                            "tax_paise": tax_paise,
                            "amount_paise": total_paise,
                            "currency": CURRENCY,
                            "status": "SUCCEEDED",
                            "payment_status": "SUCCEEDED",
                            "items": outbox_items,
                        },
                    ),
                    dict(
                        event_type="order.creation_failed",
                        aggregate_type="order",
                        aggregate_id=order_number,
                        merchant_reference=order_number,
                        correlation_id=corr_id,
                        payload_data={
                            "provider_transaction_id": provider_txn_id,
                            "payment_reference": provider_txn_id,
                            "merchant_reference": order_number,
                            "subtotal_paise": subtotal_paise,
                            "shipping_paise": shipping_paise,
                            "tax_paise": tax_paise,
                            "amount_paise": total_paise,
                            "currency": CURRENCY,
                            "status": "FAILED",
                            "failure_code": "ORDER_PERSISTENCE_FAILED",
                            "failure_reason": "Demo fault: order persistence failed after payment succeeded.",
                            "items": outbox_items,
                        },
                    ),
                ]
            )
            raise CheckoutError("Demo fault: order persistence failed after payment succeeded.")

        payment_status = "SIMULATED_PAID"

        order = Order(
            order_number=order_number,
            customer_id=customer_id,
            email=payload.email.strip().lower(),
            status="CONFIRMED",
            payment_status=payment_status,
            currency=CURRENCY,
            subtotal_paise=subtotal_paise,
            shipping_paise=shipping_paise,
            tax_paise=tax_paise,
            total_paise=total_paise,
            shipping_method=payload.shipping_method,
            shipping_address_json=json.dumps(payload.shipping_address.model_dump()),
            billing_address_json=(
                json.dumps(payload.billing_address.model_dump())
                if payload.billing_address
                else None
            ),
            items=order_items_to_create,
        )
        session.add(order)
        await session.flush()

        # Atomically create ManufacturingOrder + OrderMeasurementSnapshot for each configured item
        mfg_by_item_id: dict[str, ManufacturingOrder] = {}
        keyring = MeasurementKeyRing.from_settings() if pending_mfg else None
        for oi, cfg, snapshot, pattern, fabric in pending_mfg:
            prod_code = _generate_production_code()
            while (
                await session.scalar(
                    select(ManufacturingOrder.id).where(
                        ManufacturingOrder.production_code == prod_code
                    )
                )
                is not None
            ):
                prod_code = _generate_production_code()

            mfg = ManufacturingOrder(
                production_code=prod_code,
                order_item_id=oi.id,
                commission_id=cfg.commission_id,
                fabric_id=fabric.id,
                fabric_reserved_mm=pattern.fabric_consumption_mm * oi.quantity,
                fabric_consumed=False,
                fulfillment_mode=oi.fulfillment_mode,
                status="ORDER_ACCEPTED",
                spec_snapshot_json=json.dumps(snapshot),
                instructions_text=f"Pattern {pattern.pattern_code} v{pattern.pattern_version} · Fabric {fabric.material_code}",
            )
            session.add(mfg)
            await session.flush()
            mfg_by_item_id[oi.id] = mfg

            session.add(
                ManufacturingStageLog(
                    manufacturing_order_id=mfg.id,
                    from_status=None,
                    to_status="ORDER_ACCEPTED",
                    actor_id=customer_id or "GUEST",
                    actor_role="CUSTOMER",
                    reason="Order confirmed at checkout.",
                    created_at=now,
                )
            )

            if cfg.commission_id:
                comm = await session.scalar(
                    select(BespokeCommission).where(BespokeCommission.id == cfg.commission_id)
                )
                if comm is not None:
                    comm.status = "CONVERTED_TO_ORDER"
                    comm.updated_at = now

            if cfg.measurement_profile_id and customer_id:
                mp = await session.scalar(
                    select(CustomerMeasurementProfile).where(
                        CustomerMeasurementProfile.id == cfg.measurement_profile_id,
                        CustomerMeasurementProfile.customer_id == customer_id,
                    )
                )
                if mp is not None and mp.encrypted_payload is not None and mp.nonce is not None:
                    plain_meas = decrypt_measurements(
                        ciphertext=mp.encrypted_payload,
                        nonce=mp.nonce,
                        key_version=mp.key_version,
                        payload_version=mp.payload_version,
                        customer_id=customer_id,
                        profile_id=mp.id,
                        keyring=keyring,
                    )
                    # Re-encrypt bound to order_item_id + production_code (zero customer PII)
                    snap_env = encrypt_measurements(
                        plain_meas,
                        customer_id=oi.id,
                        profile_id=prod_code,
                        payload_version=mp.payload_version,
                        keyring=keyring,
                    )
                    session.add(
                        OrderMeasurementSnapshot(
                            order_item_id=oi.id,
                            production_code=prod_code,
                            encrypted_payload=snap_env.ciphertext,
                            nonce=snap_env.nonce,
                            key_version=snap_env.key_version,
                            payload_version=snap_env.payload_version,
                            retention_expires_at=now
                            + timedelta(days=settings.measurement_order_retention_days),
                            created_at=now,
                        )
                    )

        await session.execute(delete(CartItem).where(CartItem.cart_id == cart.id))

        # Write outbox events atomically in the exact same DB transaction as Order + Inventory
        enqueue_outbox_event(
            session,
            event_type="payment.initiated",
            aggregate_type="payment",
            aggregate_id=provider_txn_id,
            merchant_reference=order.order_number,
            correlation_id=corr_id,
            payload_data={
                "provider_transaction_id": provider_txn_id,
                "payment_reference": provider_txn_id,
                "merchant_reference": order.order_number,
                "order_id": order.id,
                "amount_paise": order.total_paise,
                "currency": CURRENCY,
                "status": "INITIATED",
            },
        )
        if outbox_items:
            enqueue_outbox_event(
                session,
                event_type="inventory.reserved",
                aggregate_type="inventory",
                aggregate_id=order.id,
                merchant_reference=order.order_number,
                correlation_id=corr_id,
                payload_data={
                    "merchant_reference": order.order_number,
                    "order_id": order.id,
                    "amount_paise": order.subtotal_paise,
                    "currency": CURRENCY,
                    "status": "RESERVED",
                    "items": outbox_items,
                },
            )
        enqueue_outbox_event(
            session,
            event_type="payment.succeeded",
            aggregate_type="payment",
            aggregate_id=provider_txn_id,
            merchant_reference=order.order_number,
            correlation_id=corr_id,
            payload_data={
                "provider_transaction_id": provider_txn_id,
                "payment_reference": provider_txn_id,
                "merchant_reference": order.order_number,
                "order_id": order.id,
                "subtotal_paise": order.subtotal_paise,
                "shipping_paise": order.shipping_paise,
                "tax_paise": order.tax_paise,
                "amount_paise": order.total_paise,
                "currency": CURRENCY,
                "status": "SUCCEEDED",
                "payment_status": "SUCCEEDED",
                "items": outbox_items,
            },
        )
        enqueue_outbox_event(
            session,
            event_type="order.created",
            aggregate_type="order",
            aggregate_id=order.id,
            merchant_reference=order.order_number,
            correlation_id=corr_id,
            payload_data={
                "provider_transaction_id": provider_txn_id,
                "payment_reference": provider_txn_id,
                "merchant_reference": order.order_number,
                "order_id": order.id,
                "amount_paise": order.total_paise,
                "currency": CURRENCY,
                "status": order.status,
                "order_status": order.status,
                "item_count": len(order_items_to_create),
            },
        )
        if payload.demo_fault == "duplicate_payment_event":
            enqueue_outbox_event(
                session,
                event_type="payment.succeeded",
                aggregate_type="payment",
                aggregate_id=provider_txn_id,
                merchant_reference=order.order_number,
                correlation_id=corr_id,
                payload_data={
                    "provider_transaction_id": provider_txn_id,
                    "merchant_reference": order.order_number,
                    "order_id": order.id,
                    "amount_paise": order.total_paise,
                    "payment_status": "SUCCEEDED",
                    "duplicate_delivery": True,
                },
            )

        await session.commit()

        loaded = await session.scalar(
            select(Order)
            .where(Order.id == order.id)
            .options(selectinload(Order.items))
        )
        assert loaded is not None
        return serialize_order(
            loaded, mfg_by_item_id=mfg_by_item_id, include_receipt_token=True
        )
    except Exception:
        await session.rollback()
        if fault_outbox_events:
            for evt_args in fault_outbox_events:
                enqueue_outbox_event(session, **evt_args)
            await session.commit()
        raise


async def get_order_by_number(
    session: AsyncSession,
    order_number: str,
    *,
    customer_id: str | None = None,
    receipt_token: str | None = None,
) -> OrderOut:
    """Retrieve an order by order_number after enforcing ownership or receipt token."""
    order = await session.scalar(
        select(Order)
        .where(Order.order_number == order_number.strip().upper())
        .options(selectinload(Order.items))
    )
    if order is None:
        raise OrderNotFoundError(f"Order '{order_number}' not found.")

    token_ok = bool(
        receipt_token
        and verify_order_receipt_token(order.id, order.order_number, receipt_token)
    )
    owner_ok = bool(
        order.customer_id is not None
        and customer_id is not None
        and order.customer_id == customer_id
    )
    if not (token_ok or owner_ok):
        raise OrderNotFoundError(f"Order '{order_number}' not found.")

    item_ids = [i.id for i in order.items]
    mfg_rows = (
        (
            await session.scalars(
                select(ManufacturingOrder).where(
                    ManufacturingOrder.order_item_id.in_(item_ids)
                )
            )
        ).all()
        if item_ids
        else []
    )
    mfg_map = {m.order_item_id: m for m in mfg_rows}
    return serialize_order(order, mfg_by_item_id=mfg_map)


async def list_orders_for_customer(
    session: AsyncSession, customer_id: str
) -> list[OrderOut]:
    """List all orders belonging to an authenticated customer."""
    orders = (
        await session.scalars(
            select(Order)
            .where(Order.customer_id == customer_id)
            .options(selectinload(Order.items))
            .order_by(Order.created_at.desc())
        )
    ).all()
    all_item_ids = [item.id for o in orders for item in o.items]
    mfg_rows = (
        (
            await session.scalars(
                select(ManufacturingOrder).where(
                    ManufacturingOrder.order_item_id.in_(all_item_ids)
                )
            )
        ).all()
        if all_item_ids
        else []
    )
    mfg_map = {m.order_item_id: m for m in mfg_rows}
    return [serialize_order(o, mfg_by_item_id=mfg_map) for o in orders]


async def update_order_fulfilment(
    session: AsyncSession,
    order_number: str,
    *,
    payload: OrderFulfilmentUpdateIn,
    customer_id: str | None = None,
    receipt_token: str | None = None,
    correlation_id: str | None = None,
) -> OrderOut:
    """Transition order or order-item fulfilment and sync Digital Wardrobe ownership."""
    from app.commerce.models import WardrobeItem

    settings = get_settings()
    _assert_demo_fault_allowed(settings, payload.demo_fault)
    corr_id = correlation_id or str(uuid.uuid4())

    order = await session.scalar(
        select(Order)
        .where(Order.order_number == order_number.strip().upper())
        .options(selectinload(Order.items))
    )
    if order is None:
        raise OrderNotFoundError(f"Order '{order_number}' not found.")

    token_ok = bool(
        receipt_token
        and verify_order_receipt_token(order.id, order.order_number, receipt_token)
    )
    owner_ok = bool(customer_id and order.customer_id == customer_id)
    if not (token_ok or owner_ok):
        raise OrderNotFoundError(f"Order '{order_number}' not found.")

    target_items = (
        [i for i in order.items if i.id == payload.order_item_id]
        if payload.order_item_id
        else list(order.items)
    )
    if not target_items:
        raise CheckoutError("Specified order item not found in this order.")

    now = datetime.now(timezone.utc)
    if payload.demo_fault == "shipment_creation_failed":
        enqueue_outbox_event(
            session,
            event_type="shipment.creation_failed",
            aggregate_type="shipment",
            aggregate_id=order.id,
            merchant_reference=order.order_number,
            correlation_id=corr_id,
            payload_data={
                "order_id": order.id,
                "merchant_reference": order.order_number,
                "amount_paise": order.total_paise,
                "reason": payload.reason or "Demo fault: shipment creation failed",
            },
        )
        await session.commit()
        raise CheckoutError("Demo fault: shipment creation failed.")

    new_status = payload.fulfilment_status
    for item in target_items:
        prev = getattr(item, "fulfilment_status", "PROCESSING")
        item.fulfilment_status = new_status
        if new_status == "DELIVERED" and item.delivered_at is None:
            item.delivered_at = now

        if new_status in ("CANCELLED", "RETURNED", "REFUNDED"):
            linked_wardrobe = (
                await session.scalars(
                    select(WardrobeItem).where(
                        WardrobeItem.order_item_id == item.id,
                        WardrobeItem.is_deleted.is_(False),
                    )
                )
            ).all()
            for w in linked_wardrobe:
                prev_own = getattr(w, "ownership_status", "CONFIRMED")
                w.ownership_status = new_status
                w.is_deleted = True
                w.deleted_at = now
                w.updated_at = now
                try:
                    hist = json.loads(getattr(w, "ownership_history_json", "[]") or "[]")
                except Exception:
                    hist = []
                hist.append(
                    {
                        "event": f"ORDER_ITEM_{new_status}",
                        "from_status": prev_own,
                        "to_status": new_status,
                        "reason": payload.reason or f"Order item transitioned from {prev} to {new_status}",
                        "timestamp": now.isoformat(),
                    }
                )
                w.ownership_history_json = json.dumps(hist)

    statuses = {i.fulfilment_status for i in order.items}
    if statuses == {"DELIVERED"}:
        order.status = "DELIVERED"
    elif "DELIVERED" in statuses:
        order.status = "PARTIALLY_DELIVERED"
    elif len(statuses) == 1:
        only = next(iter(statuses))
        if only in ("SHIPPED", "CANCELLED", "RETURNED", "REFUNDED"):
            order.status = only
    order.updated_at = now
    await session.commit()

    if order.customer_id:
        from app.commerce.intelligence.customer_intelligence import invalidate_customer_context

        invalidate_customer_context(order.customer_id)

    return await get_order_by_number(
        session,
        order.order_number,
        customer_id=customer_id,
        receipt_token=receipt_token,
    )
