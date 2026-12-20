"""Authenticated Personal Stylist API endpoints (/api/v1/intelligence/stylist)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.intelligence.gateway import (
    GatewayError,
    GatewayNotFoundError,
    GatewayPermissionError,
    GatewayTimeoutError,
)
from app.commerce.intelligence.stylist import (
    generate_stylist_alternatives,
    generate_stylist_recommendations,
    list_stylist_history,
    save_stylist_outfit,
)
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer
from app.commerce.schemas.stylist import (
    StylistRecommendIn,
    StylistRecommendOut,
    StylistSaveOutfitOut,
)
from app.commerce.services.wardrobe_service import WardrobeError

router = APIRouter(prefix="/intelligence/stylist", tags=["personal-stylist"])


def _handle_err(exc: Exception) -> None:
    if isinstance(exc, GatewayNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, GatewayPermissionError):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    if isinstance(exc, GatewayTimeoutError):
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc)) from exc
    if isinstance(exc, (GatewayError, WardrobeError)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    raise exc


@router.post("/recommend", response_model=StylistRecommendOut)
async def api_stylist_recommend(
    payload: StylistRecommendIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> StylistRecommendOut:
    try:
        return await generate_stylist_recommendations(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.get("/history", response_model=list[StylistRecommendOut])
async def api_stylist_history(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[StylistRecommendOut]:
    return await list_stylist_history(db, customer)


@router.post("/outfits/{outfit_id}/save", response_model=StylistSaveOutfitOut)
async def api_stylist_save_outfit(
    outfit_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> StylistSaveOutfitOut:
    try:
        return await save_stylist_outfit(db, customer, outfit_id)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/outfits/{outfit_id}/alternatives", response_model=StylistRecommendOut)
async def api_stylist_alternatives(
    outfit_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> StylistRecommendOut:
    try:
        return await generate_stylist_alternatives(db, customer, outfit_id)
    except Exception as exc:
        _handle_err(exc)
        raise
