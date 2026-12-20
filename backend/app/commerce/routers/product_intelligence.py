"""Product Intelligence & Structured Comparison endpoints (Milestone 18.5)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.schemas.product_intelligence import (
    ProductCompareIn,
    ProductCompareOut,
    ProductIntelligenceOut,
)
from app.commerce.services.product_intelligence_service import (
    compare_products_intelligence,
    get_product_intelligence,
)

router = APIRouter(tags=["product-intelligence"])


@router.get("/products/{slug}/intelligence", response_model=ProductIntelligenceOut)
async def api_get_product_intelligence(
    slug: str,
    db: AsyncSession = Depends(get_commerce_db),
) -> ProductIntelligenceOut:
    intel = await get_product_intelligence(db, slug)
    if intel is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found."
        )
    return intel


@router.post("/intelligence/products/compare", response_model=ProductCompareOut)
async def api_compare_products_intelligence(
    payload: ProductCompareIn,
    db: AsyncSession = Depends(get_commerce_db),
) -> ProductCompareOut:
    return await compare_products_intelligence(db, payload.product_slugs)
