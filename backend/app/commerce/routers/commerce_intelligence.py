"""FastAPI router for Milestone 14.4 Commerce Intelligence."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Cart, Customer
from app.commerce.routers.deps import (
    get_active_cart,
    get_current_customer,
    get_optional_customer,
)
from app.commerce.schemas.commerce_intelligence import (
    CartIntelligenceOut,
    CommerceDiscoverOut,
    CompleteLookOut,
    PostPurchaseInsightsOut,
)
from app.commerce.services.commerce_intelligence_service import (
    complete_look_intelligence,
    discover_commerce_products,
    get_cart_intelligence,
    get_post_purchase_insights,
)

router = APIRouter(prefix="/commerce-intelligence", tags=["commerce-intelligence"])


@router.get("/discover", response_model=CommerceDiscoverOut)
async def api_commerce_discover(
    mode: str = Query(default="similar"),
    anchor_product_id: str | None = Query(default=None),
    occasion: str | None = Query(default=None),
    max_price_inr: int | None = Query(default=None, ge=0),
    limit: int = Query(default=4, ge=1, le=12),
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> CommerceDiscoverOut:
    return await discover_commerce_products(
        db,
        customer,
        mode=mode,
        anchor_product_id=anchor_product_id,
        occasion=occasion,
        max_price_inr=max_price_inr,
        limit=limit,
    )


@router.get("/complete-look", response_model=CompleteLookOut)
async def api_commerce_complete_look(
    anchor_product_id: str = Query(..., min_length=1),
    max_price_inr: int | None = Query(default=None, ge=0),
    limit: int = Query(default=3, ge=1, le=8),
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> CompleteLookOut:
    return await complete_look_intelligence(
        db,
        customer,
        anchor_product_id=anchor_product_id,
        max_price_inr=max_price_inr,
        limit=limit,
    )


@router.get("/cart-insights", response_model=CartIntelligenceOut)
async def api_commerce_cart_insights(
    cart: Cart = Depends(get_active_cart),
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> CartIntelligenceOut:
    return await get_cart_intelligence(db, cart, customer)


@router.get("/post-purchase-insights", response_model=PostPurchaseInsightsOut)
async def api_commerce_post_purchase_insights(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> PostPurchaseInsightsOut:
    return await get_post_purchase_insights(db, customer)
