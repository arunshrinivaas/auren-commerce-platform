"""Authenticated Unified Customer Intelligence API endpoints (/api/v1/intelligence/unified)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.intelligence.customer_intelligence import (
    assemble_customer_context,
    generate_occasion_outfit,
    invalidate_customer_context,
    record_intelligence_feedback,
)
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer
from app.commerce.schemas.customer_intelligence import (
    IntelligenceFeedbackIn,
    IntelligenceFeedbackOut,
    OccasionOutfitIn,
    OccasionOutfitOut,
    UnifiedCustomerContextOut,
)

router = APIRouter(prefix="/intelligence/unified", tags=["unified-customer-intelligence"])


@router.get("/context", response_model=UnifiedCustomerContextOut)
async def api_get_unified_context(
    bypass_cache: bool = Query(default=False),
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> UnifiedCustomerContextOut:
    return await assemble_customer_context(db, customer, bypass_cache=bypass_cache)


@router.post("/occasion-outfit", response_model=OccasionOutfitOut)
async def api_generate_occasion_outfit(
    payload: OccasionOutfitIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> OccasionOutfitOut:
    return await generate_occasion_outfit(db, customer, payload)


@router.post("/feedback", response_model=IntelligenceFeedbackOut)
async def api_record_intelligence_feedback(
    payload: IntelligenceFeedbackIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> IntelligenceFeedbackOut:
    return await record_intelligence_feedback(db, customer, payload)


@router.post("/invalidate-cache", status_code=204)
async def api_invalidate_unified_cache(
    customer: Customer = Depends(get_current_customer),
) -> None:
    invalidate_customer_context(customer.id)
