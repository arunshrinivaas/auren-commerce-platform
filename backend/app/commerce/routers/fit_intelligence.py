"""Authenticated Fit Intelligence + Premium Custom Fit endpoints (/api/v1/intelligence/fit)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.intelligence.fit_intel import (
    FitIntelligenceError,
    create_saved_custom_configuration,
    delete_saved_custom_configuration,
    get_custom_fit_eligibility,
    get_fit_profile_status,
    list_saved_custom_configurations,
    recommend_fit_intelligence,
)
from app.commerce.intelligence.gateway import (
    GatewayError,
    GatewayNotFoundError,
    GatewayPermissionError,
)
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer
from app.commerce.schemas.fit_intelligence import (
    CustomConfigCreateIn,
    CustomConfigOut,
    CustomFitEligibilityOut,
    FitIntelligenceRecommendIn,
    FitIntelligenceRecommendOut,
    FitProfileStatusOut,
)
from app.commerce.services.form_service import (
    FormConflictError,
    FormEntitlementError,
    FormValidationError,
)

router = APIRouter(prefix="/intelligence/fit", tags=["fit-intelligence"])


def _handle_err(exc: Exception) -> None:
    if isinstance(exc, GatewayNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, (GatewayPermissionError, FormEntitlementError)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    if isinstance(exc, FormConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, (FitIntelligenceError, GatewayError, FormValidationError)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    raise exc


@router.get("/profile-status", response_model=FitProfileStatusOut)
async def api_fit_profile_status(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> FitProfileStatusOut:
    return await get_fit_profile_status(db, customer)


@router.post("/recommend", response_model=FitIntelligenceRecommendOut)
async def api_fit_recommend(
    payload: FitIntelligenceRecommendIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> FitIntelligenceRecommendOut:
    try:
        return await recommend_fit_intelligence(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.get("/products/{product_id}/eligibility", response_model=CustomFitEligibilityOut)
async def api_custom_fit_eligibility(
    product_id: str,
    _customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> CustomFitEligibilityOut:
    try:
        return await get_custom_fit_eligibility(db, product_id)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/custom-configurations", response_model=CustomConfigOut, status_code=status.HTTP_201_CREATED)
async def api_create_custom_config(
    payload: CustomConfigCreateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> CustomConfigOut:
    try:
        return await create_saved_custom_configuration(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.get("/custom-configurations", response_model=list[CustomConfigOut])
async def api_list_custom_configs(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[CustomConfigOut]:
    return await list_saved_custom_configurations(db, customer)


@router.delete("/custom-configurations/{configuration_id}", status_code=status.HTTP_204_NO_CONTENT)
async def api_delete_custom_config(
    configuration_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> None:
    try:
        await delete_saved_custom_configuration(db, customer, configuration_id)
    except Exception as exc:
        _handle_err(exc)
        raise
