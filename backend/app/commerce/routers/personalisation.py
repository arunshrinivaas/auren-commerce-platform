"""FastAPI router for Milestone 14.3 Personalisation Engine."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer, get_optional_customer
from app.commerce.schemas.personalisation import (
    BehaviouralEventIn,
    BehaviouralEventOut,
    PersonalisationConsentIn,
    PersonalisationProfileOut,
    PersonalisationProfileUpdateIn,
    PersonalisedRecommendationsOut,
)
from app.commerce.services.personalisation_service import (
    get_personalised_recommendations,
    get_preference_profile,
    record_behavioural_event,
    reset_personalisation_profile,
    update_personalisation_consent,
    update_preference_profile,
)

router = APIRouter(prefix="/personalisation", tags=["personalisation"])


@router.get("/preferences", response_model=PersonalisationProfileOut)
async def api_get_preferences(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> PersonalisationProfileOut:
    return await get_preference_profile(db, customer)


@router.put("/preferences", response_model=PersonalisationProfileOut)
async def api_update_preferences(
    payload: PersonalisationProfileUpdateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> PersonalisationProfileOut:
    return await update_preference_profile(db, customer, payload)


@router.post("/consent", response_model=PersonalisationProfileOut)
async def api_update_personalisation_consent(
    payload: PersonalisationConsentIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> PersonalisationProfileOut:
    return await update_personalisation_consent(db, customer, payload)


@router.post("/reset", response_model=PersonalisationProfileOut)
async def api_reset_personalisation_profile(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> PersonalisationProfileOut:
    return await reset_personalisation_profile(db, customer)


@router.post("/events", response_model=BehaviouralEventOut)
async def api_record_behavioural_event(
    payload: BehaviouralEventIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BehaviouralEventOut:
    return await record_behavioural_event(db, customer, payload)


@router.get("/recommendations", response_model=PersonalisedRecommendationsOut)
async def api_get_personalised_recommendations(
    department: str | None = Query(default=None),
    category: str | None = Query(default=None),
    product_id: str | None = Query(default=None),
    limit: int = Query(default=6, ge=1, le=20),
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> PersonalisedRecommendationsOut:
    return await get_personalised_recommendations(
        db,
        customer,
        context_department=department,
        context_category=category,
        context_product_id=product_id,
        limit=limit,
    )
