"""Customer consent and encrypted measurement profile endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer
from app.commerce.schemas.privacy import (
    ConsentAuditOut,
    ConsentOut,
    ConsentUpdateIn,
    MeasurementProfileCreateIn,
    MeasurementProfileOut,
    MeasurementProfileUpdateIn,
)
from app.commerce.services.privacy_service import (
    ConsentRequiredError,
    MeasurementNotFoundError,
    MeasurementOverwriteGuardError,
    create_measurement_profile,
    delete_measurement_profile,
    list_consent_audit_logs,
    list_consents,
    list_measurement_profiles,
    update_consent,
    update_measurement_profile,
)

router = APIRouter(tags=["privacy"])


@router.get("/account/consents", response_model=list[ConsentOut])
async def get_my_consents(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[ConsentOut]:
    return await list_consents(db, customer.id)


@router.post("/account/consents", response_model=ConsentOut)
async def set_my_consent(
    payload: ConsentUpdateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ConsentOut:
    return await update_consent(
        db,
        customer_id=customer.id,
        actor_id=customer.id,
        payload=payload,
    )


@router.get("/account/consents/history", response_model=list[ConsentAuditOut])
async def get_my_consent_history(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[ConsentAuditOut]:
    return await list_consent_audit_logs(db, customer.id)


@router.get("/account/measurements", response_model=list[MeasurementProfileOut])
async def get_my_measurements(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[MeasurementProfileOut]:
    return await list_measurement_profiles(db, customer_id=customer.id)


@router.post(
    "/account/measurements",
    response_model=MeasurementProfileOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_my_measurement(
    payload: MeasurementProfileCreateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> MeasurementProfileOut:
    try:
        return await create_measurement_profile(
            db, customer_id=customer.id, payload=payload
        )
    except ConsentRequiredError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))


@router.put(
    "/account/measurements/{profile_id}",
    response_model=MeasurementProfileOut,
)
async def edit_my_measurement(
    profile_id: str,
    payload: MeasurementProfileUpdateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> MeasurementProfileOut:
    try:
        return await update_measurement_profile(
            db, customer_id=customer.id, profile_id=profile_id, payload=payload
        )
    except ConsentRequiredError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except MeasurementOverwriteGuardError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except MeasurementNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))


@router.delete(
    "/account/measurements/{profile_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_my_measurement(
    profile_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> None:
    try:
        await delete_measurement_profile(
            db, customer_id=customer.id, profile_id=profile_id
        )
    except MeasurementNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
