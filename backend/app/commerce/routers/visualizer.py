"""Authenticated AI Outfit Visualizer API endpoints (/api/v1/intelligence/visualizer)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.intelligence.gateway import (
    GatewayError,
    GatewayNotFoundError,
    GatewayPermissionError,
)
from app.commerce.intelligence.visualizer import (
    VisualizerError,
    compose_outfit,
    delete_visualization,
    generate_outfit_visualization,
    get_visualization,
    get_visualization_image_file,
    list_visualizations,
    save_visualization,
)
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer
from app.commerce.schemas.visualizer import (
    VisualizerComposeIn,
    VisualizerComposeOut,
    VisualizerGenerateIn,
    VisualizerOut,
)
from app.commerce.services.wardrobe_service import WardrobeError, WardrobeNotFoundError, WardrobePermissionError

router = APIRouter(prefix="/intelligence/visualizer", tags=["outfit-visualizer"])


def _handle_err(exc: Exception) -> None:
    if isinstance(exc, (GatewayNotFoundError, WardrobeNotFoundError)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, (GatewayPermissionError, WardrobePermissionError)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    if isinstance(exc, (VisualizerError, GatewayError, WardrobeError)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    raise exc


@router.post("/compose", response_model=VisualizerComposeOut)
async def api_compose_outfit(
    payload: VisualizerComposeIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> VisualizerComposeOut:
    try:
        out, _, _ = await compose_outfit(db, customer, payload)
        return out
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/generate", response_model=VisualizerOut)
async def api_generate_visualization(
    payload: VisualizerGenerateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> VisualizerOut:
    try:
        return await generate_outfit_visualization(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.get("/history", response_model=list[VisualizerOut])
async def api_list_visualizations(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[VisualizerOut]:
    return await list_visualizations(db, customer)


@router.get("/{visualization_id}", response_model=VisualizerOut)
async def api_get_visualization(
    visualization_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> VisualizerOut:
    try:
        return await get_visualization(db, customer, visualization_id)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/{visualization_id}/save", response_model=VisualizerOut)
async def api_save_visualization(
    visualization_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> VisualizerOut:
    try:
        return await save_visualization(db, customer, visualization_id)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.get("/{visualization_id}/image")
async def api_get_visualization_image(
    visualization_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> FileResponse:
    try:
        path, mime = await get_visualization_image_file(db, customer, visualization_id)
        return FileResponse(
            path,
            media_type=mime,
            headers={"Cache-Control": "private, no-store"},
        )
    except Exception as exc:
        _handle_err(exc)
        raise


@router.delete("/{visualization_id}", status_code=status.HTTP_204_NO_CONTENT)
async def api_delete_visualization(
    visualization_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> None:
    try:
        await delete_visualization(db, customer, visualization_id)
    except Exception as exc:
        _handle_err(exc)
        raise
