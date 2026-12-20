"""Shopping cart service supporting ready-to-wear variants and Form configurations."""

import json
import secrets
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Cart,
    CartItem,
    Product,
    ProductConfiguration,
    ProductVariant,
)
from app.commerce.schemas import CartItemOut, CartOut
from app.commerce.services.form_service import (
    FormConflictError,
    FormEntitlementError,
    FormValidationError,
    evaluate_configuration,
)
from app.commerce.services.pricing import (
    CURRENCY,
    FREE_SHIPPING_THRESHOLD_PAISE,
    compute_shipping_paise,
)


class CartValidationError(Exception):
    """Raised when a cart operation violates stock, configuration, or ownership rules."""


class CartNotFoundError(Exception):
    """Raised when a cart item does not exist for the current session."""


def generate_cart_session_token() -> str:
    """Generate a cryptographically secure guest cart session token."""
    return secrets.token_urlsafe(32)


async def get_or_create_cart(
    session: AsyncSession,
    *,
    session_token: str | None = None,
    customer_id: str | None = None,
) -> Cart:
    """Resolve an existing cart for the session/customer or create a new one."""
    cart: Cart | None = None

    if customer_id:
        cart = await session.scalar(
            select(Cart)
            .where(Cart.customer_id == customer_id)
            .options(selectinload(Cart.items))
        )
        if cart is not None:
            return cart

    if session_token:
        stmt = select(Cart).where(Cart.session_token == session_token).options(
            selectinload(Cart.items)
        )
        candidate = await session.scalar(stmt)
        if candidate is not None:
            if candidate.customer_id is None or candidate.customer_id == customer_id:
                if customer_id and candidate.customer_id is None:
                    candidate.customer_id = customer_id
                    await session.commit()
                return candidate

    new_token = session_token if (session_token and not customer_id) else generate_cart_session_token()
    existing_token = await session.scalar(select(Cart.id).where(Cart.session_token == new_token))
    if existing_token is not None:
        new_token = generate_cart_session_token()

    cart = Cart(
        session_token=new_token,
        customer_id=customer_id,
        currency=CURRENCY,
    )
    session.add(cart)
    await session.commit()
    await session.refresh(cart)
    return cart


def _select_product_image(product: Product, color_name: str | None = None):
    if color_name:
        img = next(
            (
                i
                for i in product.images
                if i.image_path
                and i.color_name
                and i.color_name.lower() == color_name.lower()
                and i.is_primary
            ),
            None,
        )
        if img is not None:
            return img
        img = next(
            (
                i
                for i in product.images
                if i.image_path
                and i.color_name
                and i.color_name.lower() == color_name.lower()
            ),
            None,
        )
        if img is not None:
            return img
    img = next((i for i in product.images if i.image_path and i.is_primary), None)
    if img is None:
        img = next((i for i in product.images if i.image_path), None)
    return img


async def serialize_cart(session: AsyncSession, cart: Cart) -> CartOut:
    """Load cart items (RTW variants and Form configurations) with server-computed totals."""
    cart_items = (
        await session.scalars(
            select(CartItem)
            .where(CartItem.cart_id == cart.id)
            .order_by(CartItem.created_at.asc())
        )
    ).all()

    items_out: list[CartItemOut] = []
    subtotal_paise = 0
    item_count = 0

    for ci in cart_items:
        if ci.variant_id is not None:
            row = (
                await session.execute(
                    select(ProductVariant, Product)
                    .join(Product, ProductVariant.product_id == Product.id)
                    .where(ProductVariant.id == ci.variant_id)
                    .options(selectinload(Product.images))
                )
            ).first()
            if row is None:
                continue
            variant, product = row
            unit_price = (
                variant.price_override_paise
                if variant.price_override_paise is not None
                else product.price_paise
            )
            line_total = unit_price * ci.quantity
            subtotal_paise += line_total
            item_count += ci.quantity
            primary_img = _select_product_image(product, variant.color_name)

            items_out.append(
                CartItemOut(
                    id=ci.id,
                    variant_id=variant.id,
                    configuration_id=None,
                    fulfillment_mode=product.fulfillment_mode,
                    sku=variant.sku,
                    product_id=product.id,
                    product_slug=product.slug,
                    product_name=product.name,
                    color_name=variant.color_name,
                    color_hex=variant.color_hex,
                    size=variant.size,
                    quantity=ci.quantity,
                    unit_price_paise=unit_price,
                    line_total_paise=line_total,
                    available_stock=variant.stock_quantity,
                    image_path=primary_img.image_path if primary_img else None,
                    image_alt=primary_img.alt_text if primary_img else product.name,
                )
            )
        elif ci.configuration_id is not None:
            row = (
                await session.execute(
                    select(ProductConfiguration, Product)
                    .join(Product, ProductConfiguration.product_id == Product.id)
                    .where(ProductConfiguration.id == ci.configuration_id)
                    .options(selectinload(Product.images))
                )
            ).first()
            if row is None:
                continue
            cfg, product = row
            unit_price = cfg.computed_unit_price_paise
            line_total = unit_price * ci.quantity
            subtotal_paise += line_total
            item_count += ci.quantity
            primary_img = _select_product_image(product, None)
            opts = json.loads(cfg.selected_options_json or "[]")
            summary = ", ".join(o.get("label", "") for o in opts if o.get("label")) or "Customised"

            items_out.append(
                CartItemOut(
                    id=ci.id,
                    variant_id=None,
                    configuration_id=cfg.id,
                    fulfillment_mode=product.fulfillment_mode,
                    sku=f"{product.sku_prefix}-CFG-{cfg.id[:6].upper()}",
                    product_id=product.id,
                    product_slug=product.slug,
                    product_name=product.name,
                    color_name="Custom",
                    color_hex="#252522",
                    size="MTO",
                    quantity=ci.quantity,
                    unit_price_paise=unit_price,
                    line_total_paise=line_total,
                    available_stock=20,
                    image_path=primary_img.image_path if primary_img else None,
                    image_alt=primary_img.alt_text if primary_img else product.name,
                    configuration_summary=summary,
                )
            )

    shipping_paise = compute_shipping_paise(subtotal_paise)
    total_paise = subtotal_paise + shipping_paise

    return CartOut(
        id=cart.id,
        session_token=cart.session_token,
        currency=cart.currency,
        items=items_out,
        item_count=item_count,
        subtotal_paise=subtotal_paise,
        shipping_paise=shipping_paise,
        free_shipping_threshold_paise=FREE_SHIPPING_THRESHOLD_PAISE,
        total_paise=total_paise,
    )


async def add_cart_item(
    session: AsyncSession,
    cart: Cart,
    *,
    variant_id: str | None = None,
    configuration_id: str | None = None,
    quantity: int = 1,
) -> CartOut:
    """Add a variant or Form configuration to the cart after server-side validation."""
    if quantity <= 0:
        raise CartValidationError("Quantity must be at least 1.")
    if bool(variant_id) == bool(configuration_id):
        raise CartValidationError("Provide exactly one of variant_id or configuration_id.")

    if variant_id is not None:
        row = (
            await session.execute(
                select(ProductVariant, Product)
                .join(Product, ProductVariant.product_id == Product.id)
                .where(
                    ProductVariant.id == variant_id,
                    ProductVariant.is_active.is_(True),
                    Product.is_active.is_(True),
                    Product.approval_status == "APPROVED",
                )
            )
        ).first()
        if row is None:
            raise CartValidationError("Selected product variant is unavailable.")

        variant, product = row
        unit_price = (
            variant.price_override_paise
            if variant.price_override_paise is not None
            else product.price_paise
        )
        existing_item = await session.scalar(
            select(CartItem).where(
                CartItem.cart_id == cart.id,
                CartItem.variant_id == variant_id,
            )
        )
        new_qty = quantity + (existing_item.quantity if existing_item else 0)
        if new_qty > variant.stock_quantity:
            raise CartValidationError(
                f"Insufficient stock for {product.name} ({variant.size}). "
                f"Available: {variant.stock_quantity}."
            )
        if existing_item is None:
            session.add(
                CartItem(
                    cart_id=cart.id,
                    variant_id=variant_id,
                    configuration_id=None,
                    quantity=new_qty,
                    unit_price_paise=unit_price,
                )
            )
        else:
            existing_item.quantity = new_qty
            existing_item.unit_price_paise = unit_price
    else:
        assert configuration_id is not None
        cfg = await session.scalar(
            select(ProductConfiguration).where(ProductConfiguration.id == configuration_id)
        )
        if cfg is None or cfg.status not in ("DRAFT", "LOCKED_IN_CART"):
            raise CartValidationError("Selected configuration is unavailable.")

        # Ownership check
        if cfg.customer_id is not None and cfg.customer_id != cart.customer_id:
            raise CartValidationError("Configuration does not belong to the active customer.")
        if cfg.customer_id is None and cfg.session_token and cfg.session_token != cart.session_token:
            raise CartValidationError("Configuration does not belong to the active session.")

        product = await session.scalar(
            select(Product).where(
                Product.id == cfg.product_id,
                Product.is_active.is_(True),
                Product.approval_status == "APPROVED",
            )
        )
        if product is None or not cfg.base_pattern_id or not cfg.fabric_id:
            raise CartValidationError("Configured product is unavailable.")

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
                customer_id=cart.customer_id,
            )
        except (FormValidationError, FormEntitlementError, FormConflictError) as exc:
            raise CartValidationError(str(exc)) from exc

        cfg.status = "LOCKED_IN_CART"
        cfg.computed_unit_price_paise = evaluated["total_unit_price_paise"]
        cfg.price_breakdown_json = json.dumps(evaluated["price_breakdown"])

        existing_item = await session.scalar(
            select(CartItem).where(
                CartItem.cart_id == cart.id,
                CartItem.configuration_id == configuration_id,
            )
        )
        new_qty = quantity + (existing_item.quantity if existing_item else 0)
        if existing_item is None:
            session.add(
                CartItem(
                    cart_id=cart.id,
                    variant_id=None,
                    configuration_id=configuration_id,
                    quantity=new_qty,
                    unit_price_paise=cfg.computed_unit_price_paise,
                )
            )
        else:
            existing_item.quantity = new_qty
            existing_item.unit_price_paise = cfg.computed_unit_price_paise

    await session.commit()
    return await serialize_cart(session, cart)


async def update_cart_item(
    session: AsyncSession,
    cart: Cart,
    *,
    item_id: str,
    quantity: int,
) -> CartOut:
    """Update a cart item quantity (or remove when quantity == 0) within the owned cart."""
    cart_item = await session.scalar(
        select(CartItem).where(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id,
        )
    )
    if cart_item is None:
        raise CartNotFoundError("Cart item not found for this session.")

    if quantity == 0:
        await session.delete(cart_item)
        await session.commit()
        return await serialize_cart(session, cart)

    if quantity < 0:
        raise CartValidationError("Quantity cannot be negative.")

    if cart_item.variant_id is not None:
        row = (
            await session.execute(
                select(ProductVariant, Product)
                .join(Product, ProductVariant.product_id == Product.id)
                .where(
                    ProductVariant.id == cart_item.variant_id,
                    ProductVariant.is_active.is_(True),
                    Product.is_active.is_(True),
                )
            )
        ).first()
        if row is None:
            raise CartValidationError("Selected product variant is no longer available.")
        variant, product = row
        if quantity > variant.stock_quantity:
            raise CartValidationError(
                f"Insufficient stock for {product.name} ({variant.size}). "
                f"Available: {variant.stock_quantity}."
            )
        unit_price = (
            variant.price_override_paise
            if variant.price_override_paise is not None
            else product.price_paise
        )
        cart_item.quantity = quantity
        cart_item.unit_price_paise = unit_price
    else:
        cart_item.quantity = quantity

    await session.commit()
    return await serialize_cart(session, cart)


async def remove_cart_item(
    session: AsyncSession,
    cart: Cart,
    *,
    item_id: str,
) -> CartOut:
    """Remove an item from the owned cart."""
    cart_item = await session.scalar(
        select(CartItem).where(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id,
        )
    )
    if cart_item is None:
        raise CartNotFoundError("Cart item not found for this session.")

    await session.delete(cart_item)
    await session.commit()
    return await serialize_cart(session, cart)


async def merge_guest_cart_into_customer(
    session: AsyncSession,
    *,
    guest_session_token: str | None,
    customer_id: str,
) -> None:
    """Merge a guest cart's items into the authenticated customer's cart on login."""
    if not guest_session_token:
        return

    guest_cart = await session.scalar(
        select(Cart)
        .where(
            Cart.session_token == guest_session_token,
            Cart.customer_id.is_(None),
        )
        .options(selectinload(Cart.items))
    )
    if guest_cart is None or not guest_cart.items:
        return

    customer_cart = await session.scalar(
        select(Cart)
        .where(Cart.customer_id == customer_id)
        .options(selectinload(Cart.items))
    )

    if customer_cart is None:
        guest_cart.customer_id = customer_id
        await session.commit()
        return

    existing_by_variant = {
        item.variant_id: item for item in customer_cart.items if item.variant_id
    }
    for guest_item in list(guest_cart.items):
        if guest_item.variant_id is None:
            continue
        variant = await session.scalar(
            select(ProductVariant).where(
                ProductVariant.id == guest_item.variant_id,
                ProductVariant.is_active.is_(True),
            )
        )
        if variant is None or variant.stock_quantity <= 0:
            continue

        if guest_item.variant_id in existing_by_variant:
            target = existing_by_variant[guest_item.variant_id]
            target.quantity = min(
                target.quantity + guest_item.quantity,
                variant.stock_quantity,
            )
        else:
            capped_qty = min(guest_item.quantity, variant.stock_quantity)
            session.add(
                CartItem(
                    cart_id=customer_cart.id,
                    variant_id=guest_item.variant_id,
                    configuration_id=None,
                    quantity=capped_qty,
                    unit_price_paise=guest_item.unit_price_paise,
                )
            )

    await session.delete(guest_cart)
    await session.commit()
