"""Unified Commerce Intelligence Service (Milestone 14.4)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.commerce.models import (
    Cart,
    Customer,
    Order,
    Product,
    ProductRitualSpec,
    WardrobeItem,
)
from app.commerce.schemas.commerce_intelligence import (
    CartInsightNoticeOut,
    CartIntelligenceOut,
    CommerceDiscoverOut,
    CommerceProductRecOut,
    CompleteLookOut,
    PostPurchaseInsightsOut,
    ReplenishmentCandidateOut,
)
from app.commerce.services.cart_service import serialize_cart
from app.commerce.services.personalisation_service import (
    get_personalised_recommendations,
    get_preference_profile,
)

_COMPATIBLE_CATEGORIES: dict[str, tuple[str, ...]] = {
    "shirts": ("trousers", "denim", "footwear", "accessories", "outerwear"),
    "t-shirts": ("denim", "trousers", "outerwear", "footwear", "accessories"),
    "trousers": ("shirts", "knitwear", "footwear", "accessories", "outerwear"),
    "denim": ("shirts", "t-shirts", "knitwear", "footwear", "accessories"),
    "outerwear": ("shirts", "trousers", "knitwear", "denim", "footwear"),
    "knitwear": ("trousers", "denim", "outerwear", "shirts", "footwear"),
    "footwear": ("trousers", "denim", "shirts", "accessories"),
    "accessories": ("shirts", "outerwear", "knitwear", "trousers"),
    "underwear": ("shirts", "t-shirts", "trousers"),
}

_TOP_CATS = {"shirts", "t-shirts", "knitwear", "outerwear"}
_BOTTOM_CATS = {"trousers", "denim"}


def _primary_image(p: Product) -> str | None:
    if not p.images:
        return None
    primary = next((img for img in p.images if img.is_primary), p.images[0])
    return primary.image_path


def _is_purchasable(p: Product) -> bool:
    if not p.is_active or p.approval_status != "APPROVED":
        return False
    if getattr(p, "is_coming_soon", False):
        return False
    return any(v.is_active and v.stock_quantity > 0 for v in p.variants)


async def _load_purchasable_catalog(session: AsyncSession) -> list[Product]:
    rows = (
        await session.scalars(
            select(Product)
            .options(
                selectinload(Product.category),
                selectinload(Product.variants),
                selectinload(Product.images),
                selectinload(Product.ritual_spec),
            )
            .where(
                Product.is_active.is_(True),
                Product.approval_status == "APPROVED",
            )
            .order_by(Product.slug.asc())
        )
    ).all()
    return [p for p in rows if _is_purchasable(p)]


def _to_rec(
    p: Product, reason: str, owned: bool = False
) -> CommerceProductRecOut:
    return CommerceProductRecOut(
        product_id=p.id,
        slug=p.slug,
        name=p.name,
        subtitle=p.subtitle,
        category_slug=p.category.slug if p.category else "",
        category_name=p.category.name if p.category else "Catalogue",
        price_paise=p.price_paise,
        primary_image_path=_primary_image(p),
        reason=reason,
        owned_in_wardrobe=owned,
    )


async def discover_commerce_products(
    session: AsyncSession,
    customer: Customer | None,
    *,
    mode: str = "similar",
    anchor_product_id: str | None = None,
    occasion: str | None = None,
    max_price_inr: int | None = None,
    limit: int = 4,
) -> CommerceDiscoverOut:
    catalog = await _load_purchasable_catalog(session)
    anchor = next((p for p in catalog if p.id == anchor_product_id), None)
    if anchor is None and anchor_product_id:
        anchor = await session.scalar(
            select(Product)
            .options(selectinload(Product.category))
            .where(Product.id == anchor_product_id)
        )

    excl_cats: set[str] = set()
    excl_prods: set[str] = set()
    budget_paise = max_price_inr * 100 if max_price_inr is not None else None
    if customer is not None:
        prof = await get_preference_profile(session, customer)
        excl_cats = {c.lower() for c in prof.excluded_categories}
        excl_prods = set(prof.excluded_product_ids)
        if budget_paise is None and prof.budget_max_paise is not None:
            budget_paise = prof.budget_max_paise

    candidates: list[CommerceProductRecOut] = []
    seen: set[str] = set()

    for p in catalog:
        if p.id == anchor_product_id or p.id in excl_prods:
            continue
        cat_slug = (p.category.slug if p.category else "").lower()
        cat_name = p.category.name if p.category else "Catalogue"
        if cat_slug in excl_cats or cat_name.lower() in excl_cats:
            continue
        if budget_paise is not None and p.price_paise > budget_paise:
            continue

        reason = "Curated available AUREN piece."
        include = True

        if mode == "similar" and anchor is not None:
            a_cat = (anchor.category.slug if anchor.category else "").lower()
            if cat_slug != a_cat:
                include = False
            else:
                reason = f"Similar {cat_name.lower()} silhouette to {anchor.name}."
        elif mode == "alternatives" and anchor is not None:
            a_cat = (anchor.category.slug if anchor.category else "").lower()
            if cat_slug != a_cat:
                include = False
            elif p.price_paise < anchor.price_paise:
                reason = f"More accessible {cat_name.lower()} alternative to {anchor.name}."
            else:
                reason = f"Alternative {cat_name.lower()} option to {anchor.name}."
        elif mode == "cross_category" and anchor is not None:
            a_cat = (anchor.category.slug if anchor.category else "").lower()
            if cat_slug == a_cat:
                include = False
            else:
                reason = f"Cross-category {cat_name.lower()} pairing for {anchor.name}."
        elif mode == "new_arrivals":
            if not p.is_new_arrival:
                include = False
            else:
                reason = "New arrival currently in stock."
        elif mode == "occasion" and occasion:
            occ_l = occasion.lower()
            if (
                occ_l in p.description.lower()
                or occ_l in p.subtitle.lower()
                or cat_slug in ("shirts", "trousers", "knitwear", "outerwear", "footwear")
            ):
                reason = f"Suited for {occasion}."
            else:
                include = False

        if include and p.id not in seen:
            seen.add(p.id)
            candidates.append(_to_rec(p, reason))

    # If personalised recommendations exist and mode is general, boost personalised order
    if customer is not None and mode in ("cross_category", "occasion") and len(candidates) < limit:
        pers = await get_personalised_recommendations(
            session, customer, context_product_id=anchor_product_id, limit=limit
        )
        for item in pers.items:
            if item.product_id not in seen and (
                budget_paise is None or item.price_paise <= budget_paise
            ):
                seen.add(item.product_id)
                candidates.append(
                    CommerceProductRecOut(
                        product_id=item.product_id,
                        slug=item.slug,
                        name=item.name,
                        subtitle=item.subtitle,
                        category_slug=item.category_slug,
                        category_name=item.category_name,
                        price_paise=item.price_paise,
                        primary_image_path=item.primary_image_path,
                        reason=item.explanation,
                    )
                )

    safe_mode = (
        mode
        if mode in ("similar", "alternatives", "cross_category", "occasion", "new_arrivals")
        else "similar"
    )
    return CommerceDiscoverOut(mode=safe_mode, items=candidates[:limit])  # type: ignore[arg-type]


async def complete_look_intelligence(
    session: AsyncSession,
    customer: Customer | None,
    *,
    anchor_product_id: str,
    max_price_inr: int | None = None,
    limit: int = 3,
) -> CompleteLookOut:
    catalog = await _load_purchasable_catalog(session)
    anchor = next((p for p in catalog if p.id == anchor_product_id), None)
    if anchor is None:
        anchor = await session.scalar(
            select(Product)
            .options(selectinload(Product.category))
            .where(Product.id == anchor_product_id)
        )
    anchor_name = anchor.name if anchor else "Selected Piece"
    anchor_cat = (anchor.category.slug if anchor and anchor.category else "").lower()
    compat_cats = _COMPATIBLE_CATEGORIES.get(
        anchor_cat, ("trousers", "shirts", "accessories")
    )

    budget_paise = max_price_inr * 100 if max_price_inr is not None else None
    excl_cats: set[str] = set()
    excl_prods: set[str] = set()
    owned_cats: set[str] = set()
    if customer is not None:
        prof = await get_preference_profile(session, customer)
        excl_cats = {c.lower() for c in prof.excluded_categories}
        excl_prods = set(prof.excluded_product_ids)
        if budget_paise is None and prof.budget_max_paise is not None:
            budget_paise = prof.budget_max_paise
        wardrobe_rows = (
            await session.scalars(
                select(WardrobeItem).where(
                    WardrobeItem.customer_id == customer.id,
                    WardrobeItem.is_deleted.is_(False),
                )
            )
        ).all()
        owned_cats = {w.category.lower() for w in wardrobe_rows}

    chosen: list[CommerceProductRecOut] = []
    used_cats: set[str] = set()
    seen_ids: set[str] = {anchor_product_id}

    # First pass: pick 1 item per compatible category (diversity + no duplicates)
    for target_cat in compat_cats:
        if len(chosen) >= limit:
            break
        if target_cat in excl_cats:
            continue
        for p in catalog:
            if p.id in seen_ids or p.id in excl_prods:
                continue
            p_cat = (p.category.slug if p.category else "").lower()
            if p_cat != target_cat or p_cat in used_cats:
                continue
            if budget_paise is not None and p.price_paise > budget_paise:
                continue
            cat_name = p.category.name if p.category else "Catalogue"
            owned_note = (
                " (pairs with your wardrobe)"
                if cat_name.lower() in owned_cats or target_cat in owned_cats
                else ""
            )
            reason = f"Complements {anchor_name} in {cat_name.lower()}{owned_note}."
            chosen.append(_to_rec(p, reason))
            seen_ids.add(p.id)
            used_cats.add(p_cat)
            break

    # Fallback pass if fewer than limit
    if len(chosen) < limit:
        for p in catalog:
            if len(chosen) >= limit:
                break
            if p.id in seen_ids or p.id in excl_prods:
                continue
            p_cat = (p.category.slug if p.category else "").lower()
            if p_cat in excl_cats or p_cat == anchor_cat:
                continue
            if budget_paise is not None and p.price_paise > budget_paise:
                continue
            cat_name = p.category.name if p.category else "Catalogue"
            chosen.append(_to_rec(p, f"Balances {anchor_name} across {cat_name.lower()}."))
            seen_ids.add(p.id)

    return CompleteLookOut(
        anchor_product_id=anchor_product_id,
        anchor_product_name=anchor_name,
        items=chosen,
        owned_matching_count=len(owned_cats),
    )


async def get_cart_intelligence(
    session: AsyncSession,
    cart: Cart,
    customer: Customer | None,
) -> CartIntelligenceOut:
    # Strictly read-only: serializes cart without modifying any item/quantity/price
    cart_out = await serialize_cart(session, cart)
    if not cart_out.items:
        return CartIntelligenceOut(item_count=0)

    catalog = await _load_purchasable_catalog(session)
    by_id = {p.id: p for p in catalog}

    cart_prod_ids = {it.product_id for it in cart_out.items}
    cart_cats = {
        (by_id[it.product_id].category.slug.lower() if it.product_id in by_id and by_id[it.product_id].category else "")
        for it in cart_out.items
    }

    notices: list[CartInsightNoticeOut] = []
    has_top = bool(cart_cats & _TOP_CATS)
    has_bottom = bool(cart_cats & _BOTTOM_CATS)

    if has_top and not has_bottom:
        notices.append(
            CartInsightNoticeOut(
                kind="INCOMPLETE_OUTFIT",
                message="Your bag includes upper-body pieces without tailored trousers or denim.",
            )
        )
    elif has_bottom and not has_top:
        notices.append(
            CartInsightNoticeOut(
                kind="INCOMPLETE_OUTFIT",
                message="Your bag includes trousers/denim — consider pairing with a shirt or knit.",
            )
        )

    for it in cart_out.items:
        if it.configuration_id and getattr(it, "is_reprice_required", False):
            notices.append(
                CartInsightNoticeOut(
                    kind="CONFIG_CHECK",
                    message=f"Custom configuration for {it.product_name} requires price confirmation before checkout.",
                )
            )
        if it.available_stock <= 0:
            notices.append(
                CartInsightNoticeOut(
                    kind="CONFIG_CHECK",
                    message=f"{it.product_name} ({it.size}) is currently unavailable.",
                )
            )

    if any(it.size for it in cart_out.items):
        notices.append(
            CartInsightNoticeOut(
                kind="FIT_GUIDANCE",
                message="Verify selected sizes against your saved measurement profile on each garment page if unsure.",
            )
        )

    anchor_id = cart_out.items[0].product_id
    look = await complete_look_intelligence(
        session, customer, anchor_product_id=anchor_id, limit=3
    )
    complementary = [
        item for item in look.items if item.product_id not in cart_prod_ids
    ]

    return CartIntelligenceOut(
        item_count=cart_out.item_count,
        notices=notices,
        complementary_items=complementary,
    )


async def get_post_purchase_insights(
    session: AsyncSession, customer: Customer
) -> PostPurchaseInsightsOut:
    orders = (
        await session.scalars(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.customer_id == customer.id)
            .order_by(Order.created_at.desc())
        )
    ).all()

    purchased_ids: list[str] = []
    for o in orders:
        for oi in o.items:
            if oi.product_id and oi.product_id not in purchased_ids:
                purchased_ids.append(oi.product_id)

    if not purchased_ids:
        return PostPurchaseInsightsOut(
            purchased_count=0,
            replenishment_candidates=[],
            complementary_items=[],
            styling_note="Place your first order to unlock purchase-aware care, replenishment, and styling guidance.",
        )

    purchased_prods = (
        await session.scalars(
            select(Product)
            .options(selectinload(Product.ritual_spec))
            .where(Product.id.in_(purchased_ids))
        )
    ).all()

    replenish: list[ReplenishmentCandidateOut] = []
    for p in purchased_prods:
        # Only genuine consumable Rituals items with ProductRitualSpec qualify
        if p.ritual_spec is not None and _is_purchasable(p):
            note = "Verified AUREN Rituals consumable."
            if p.ritual_spec.shelf_life_months:
                note += f" Shelf life: {p.ritual_spec.shelf_life_months} months."
            replenish.append(
                ReplenishmentCandidateOut(
                    product_id=p.id,
                    slug=p.slug,
                    name=p.name,
                    volume_ml=p.ritual_spec.volume_ml,
                    shelf_life_months=p.ritual_spec.shelf_life_months,
                    usage_ritual=p.ritual_spec.usage_ritual,
                    note=note,
                )
            )

    look = await complete_look_intelligence(
        session, customer, anchor_product_id=purchased_ids[0], limit=3
    )
    complementary = [
        item for item in look.items if item.product_id not in set(purchased_ids)
    ]

    return PostPurchaseInsightsOut(
        purchased_count=len(purchased_ids),
        replenishment_candidates=replenish,
        complementary_items=complementary,
        styling_note=f"Purchase-aware pairing anchored around your {purchased_prods[0].name if purchased_prods else 'recent order'}.",
    )
