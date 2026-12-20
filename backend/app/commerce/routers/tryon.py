"""Authenticated 3D Virtual Try-On API endpoints (/api/v1/intelligence/tryon)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.intelligence.gateway import GatewayNotFoundError, GatewayPermissionError
from app.commerce.intelligence.garment_fitter import build_customer_garment_glb
from app.commerce.intelligence.reconstruction_engine import (
    ReconstructionTimeoutError,
    ReconstructionUnavailableError,
    ReconstructionValidationError,
    get_customer_reconstructed_glb_path,
)
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer
from app.commerce.schemas.tryon import (
    AppearanceProfileOut,
    AppearanceUpdateIn,
    BodyModelResponseOut,
    CameraEstimateIn,
    ConfirmMeasurementsIn,
    ReconstructFromVideoIn,
    TryOnSavedItemOut,
    TryOnSaveIn,
    TryOnSessionIn,
    TryOnSessionOut,
    VideoCalibrationIn,
)
from app.commerce.services.privacy_service import (
    ConsentRequiredError,
    MeasurementNotFoundError,
    MeasurementOverwriteGuardError,
)
from app.commerce.services.tryon_service import (
    TryOnError,
    TryOnNotFoundError,
    approve_reconstructed_profile,
    build_tryon_session,
    confirm_measurements,
    delete_tryon_visualization,
    get_body_model,
    list_tryon_visualizations,
    reconstruct_body_from_video,
    save_camera_estimate,
    save_tryon_visualization,
    save_video_capture,
    update_appearance_profile,
)

router = APIRouter(prefix="/intelligence/tryon", tags=["virtual-tryon"])


def _handle_err(exc: Exception) -> None:
    if isinstance(exc, (TryOnNotFoundError, GatewayNotFoundError, MeasurementNotFoundError)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, (ConsentRequiredError, GatewayPermissionError)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    if isinstance(exc, MeasurementOverwriteGuardError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, ReconstructionUnavailableError):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    if isinstance(exc, ReconstructionTimeoutError):
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc)) from exc
    if isinstance(exc, ReconstructionValidationError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if isinstance(exc, (TryOnError, ValueError)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    raise exc


@router.get("/body-model", response_model=BodyModelResponseOut)
async def api_get_body_model(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BodyModelResponseOut:
    return await get_body_model(db, customer)


@router.post("/camera-estimate", response_model=BodyModelResponseOut)
async def api_save_camera_estimate(
    payload: CameraEstimateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BodyModelResponseOut:
    try:
        return await save_camera_estimate(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/video-capture", response_model=BodyModelResponseOut)
async def api_save_video_capture(
    payload: VideoCalibrationIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BodyModelResponseOut:
    try:
        return await save_video_capture(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/appearance", response_model=AppearanceProfileOut)
async def api_update_appearance(
    payload: AppearanceUpdateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> AppearanceProfileOut:
    try:
        return await update_appearance_profile(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/reconstruct-from-video", response_model=BodyModelResponseOut)
async def api_reconstruct_from_video(
    payload: ReconstructFromVideoIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BodyModelResponseOut:
    try:
        return await reconstruct_body_from_video(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/approve-reconstruction", response_model=BodyModelResponseOut)
async def api_approve_reconstruction(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BodyModelResponseOut:
    try:
        return await approve_reconstructed_profile(db, customer)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.get("/model.glb")
async def api_get_reconstructed_glb(
    customer: Customer = Depends(get_current_customer),
) -> FileResponse:
    glb_path = get_customer_reconstructed_glb_path(customer.id)
    if glb_path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No reconstructed MHR model found for this customer.",
        )
    return FileResponse(
        path=str(glb_path),
        media_type="model/gltf-binary",
        filename="auren_mhr_body.glb",
    )


@router.get("/garment.glb")
async def api_get_fitted_garment_glb(
    product_slug: str,
    size: str = "M",
    color: str = "Stone",
    customer: Customer = Depends(get_current_customer),
) -> FileResponse:
    res = await build_customer_garment_glb(
        customer_id=customer.id,
        product_slug=product_slug,
        size=size,
        color_name=color,
    )
    if res is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No reconstructed body or supported garment asset found for this selection.",
        )
    glb_path, _ = res
    return FileResponse(
        path=str(glb_path),
        media_type="model/gltf-binary",
        filename=glb_path.name,
    )


@router.post("/confirm-measurements", response_model=BodyModelResponseOut)
async def api_confirm_measurements(
    payload: ConfirmMeasurementsIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> BodyModelResponseOut:
    try:
        return await confirm_measurements(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/session", response_model=TryOnSessionOut)
async def api_tryon_session(
    payload: TryOnSessionIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> TryOnSessionOut:
    try:
        return await build_tryon_session(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/save", response_model=TryOnSavedItemOut, status_code=status.HTTP_201_CREATED)
async def api_save_tryon(
    payload: TryOnSaveIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> TryOnSavedItemOut:
    try:
        return await save_tryon_visualization(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.get("/history", response_model=list[TryOnSavedItemOut])
async def api_list_tryon_history(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[TryOnSavedItemOut]:
    return await list_tryon_visualizations(db, customer)


@router.delete("/{visualization_id}", status_code=status.HTTP_204_NO_CONTENT)
async def api_delete_tryon(
    visualization_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> None:
    try:
        await delete_tryon_visualization(db, customer, visualization_id)
    except Exception as exc:
        _handle_err(exc)
        raise
