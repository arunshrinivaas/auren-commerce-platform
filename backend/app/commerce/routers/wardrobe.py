"""Authenticated Digital Wardrobe API endpoints (/api/v1/intelligence/wardrobe)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer
from app.commerce.schemas.wardrobe import (
    WardrobeConfirmIn,
    WardrobeFromOrderItemIn,
    WardrobeItemOut,
    WardrobeListOut,
    WardrobeManualCreateIn,
    WardrobeOutfitCreateIn,
    WardrobeOutfitOut,
    WardrobeOutfitUpdateIn,
    WardrobeUpdateIn,
)
from app.commerce.services.wardrobe_service import (
    WardrobeError,
    WardrobeNotFoundError,
    WardrobePermissionError,
    WardrobeValidationError,
    add_verified_auren_purchase,
    confirm_wardrobe_item,
    create_manual_wardrobe_item,
    create_wardrobe_outfit,
    delete_wardrobe_item,
    delete_wardrobe_outfit,
    get_private_wardrobe_image,
    get_wardrobe_item,
    list_wardrobe_items,
    list_wardrobe_outfits,
    purge_customer_wardrobe,
    reanalyse_wardrobe_item,
    update_wardrobe_item,
    update_wardrobe_outfit,
    upload_wardrobe_image_item,
)

router = APIRouter(prefix="/intelligence/wardrobe", tags=["digital-wardrobe"])


def _raise_http(exc: WardrobeError) -> None:
    if isinstance(exc, WardrobeNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, WardrobePermissionError):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    if isinstance(exc, WardrobeValidationError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/items", response_model=WardrobeListOut)
async def api_list_wardrobe_items(
    category: str | None = Query(default=None),
    color: str | None = Query(default=None),
    material: str | None = Query(default=None),
    occasion: str | None = Query(default=None),
    source_type: str | None = Query(default=None),
    q: str | None = Query(default=None),
    favourites_only: bool = Query(default=False),
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WardrobeListOut:
    return await list_wardrobe_items(
        db,
        customer,
        category=category,
        color=color,
        material=material,
        occasion=occasion,
        source_type=source_type,
        q=q,
        favourites_only=favourites_only,
    )


@router.post("/purge")
async def api_purge_wardrobe(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, int]:
    removed = await purge_customer_wardrobe(db, customer)
    return {"purged_items": removed}


@router.get("/items/{item_id}", response_model=WardrobeItemOut)
async def api_get_wardrobe_item(
    item_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WardrobeItemOut:
    try:
        return await get_wardrobe_item(db, customer, item_id)
    except WardrobeError as exc:
        _raise_http(exc)


@router.post("/items", response_model=WardrobeItemOut, status_code=status.HTTP_201_CREATED)
async def api_create_manual_wardrobe_item(
    payload: WardrobeManualCreateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WardrobeItemOut:
    return await create_manual_wardrobe_item(db, customer, payload)


@router.post("/items/upload", response_model=WardrobeItemOut, status_code=status.HTTP_201_CREATED)
async def api_upload_wardrobe_item(
    file: UploadFile = File(...),
    hint_name: str = Form(default=""),
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WardrobeItemOut:
    try:
        raw = await file.read()
        return await upload_wardrobe_image_item(
            db,
            customer,
            raw_bytes=raw,
            content_type=file.content_type or "application/octet-stream",
            hint_name=hint_name,
        )
    except WardrobeError as exc:
        _raise_http(exc)


@router.post("/items/{item_id}/analyse", response_model=WardrobeItemOut)
async def api_analyse_wardrobe_item(
    item_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WardrobeItemOut:
    try:
        return await reanalyse_wardrobe_item(db, customer, item_id)
    except WardrobeError as exc:
        _raise_http(exc)


@router.post("/items/{item_id}/confirm", response_model=WardrobeItemOut)
async def api_confirm_wardrobe_item(
    item_id: str,
    payload: WardrobeConfirmIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WardrobeItemOut:
    try:
        return await confirm_wardrobe_item(db, customer, item_id, payload)
    except WardrobeError as exc:
        _raise_http(exc)


@router.patch("/items/{item_id}", response_model=WardrobeItemOut)
async def api_update_wardrobe_item(
    item_id: str,
    payload: WardrobeUpdateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WardrobeItemOut:
    try:
        return await update_wardrobe_item(db, customer, item_id, payload)
    except WardrobeError as exc:
        _raise_http(exc)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def api_delete_wardrobe_item(
    item_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> None:
    try:
        await delete_wardrobe_item(db, customer, item_id)
    except WardrobeError as exc:
        _raise_http(exc)


@router.post("/from-order-item", response_model=WardrobeItemOut, status_code=status.HTTP_201_CREATED)
async def api_add_verified_purchase(
    payload: WardrobeFromOrderItemIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WardrobeItemOut:
    try:
        return await add_verified_auren_purchase(db, customer, payload)
    except WardrobeError as exc:
        _raise_http(exc)


@router.get("/images/{image_id}/file")
async def api_get_private_wardrobe_image(
    image_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> FileResponse:
    try:
        path, mime = await get_private_wardrobe_image(db, customer, image_id)
        return FileResponse(
            path,
            media_type=mime,
            headers={"Cache-Control": "private, no-store"},
        )
    except WardrobeError as exc:
        _raise_http(exc)


@router.get("/outfits", response_model=list[WardrobeOutfitOut])
async def api_list_wardrobe_outfits(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[WardrobeOutfitOut]:
    return await list_wardrobe_outfits(db, customer)


@router.post("/outfits", response_model=WardrobeOutfitOut, status_code=status.HTTP_201_CREATED)
async def api_create_wardrobe_outfit(
    payload: WardrobeOutfitCreateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WardrobeOutfitOut:
    try:
        return await create_wardrobe_outfit(db, customer, payload)
    except WardrobeError as exc:
        _raise_http(exc)


@router.patch("/outfits/{outfit_id}", response_model=WardrobeOutfitOut)
async def api_update_wardrobe_outfit(
    outfit_id: str,
    payload: WardrobeOutfitUpdateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WardrobeOutfitOut:
    try:
        return await update_wardrobe_outfit(db, customer, outfit_id, payload)
    except WardrobeError as exc:
        _raise_http(exc)


@router.delete("/outfits/{outfit_id}", status_code=status.HTTP_204_NO_CONTENT)
async def api_delete_wardrobe_outfit(
    outfit_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> None:
    try:
        await delete_wardrobe_outfit(db, customer, outfit_id)
    except WardrobeError as exc:
        _raise_http(exc)
