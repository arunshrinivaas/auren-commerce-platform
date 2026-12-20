"""FastAPI router for Milestone 13.5 Post-Purchase Care Agent."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.routers.deps import get_current_customer
from app.commerce.database import get_commerce_db
from app.commerce.intelligence.care import (
    CareConsentRequiredError,
    CareValidationError,
    ask_care_question,
    create_care_reminder,
    delete_care_reminder,
    get_customer_order_items,
    get_product_care_details,
    list_care_history,
    list_care_reminders,
    list_customer_care_orders,
    update_care_reminder,
)
from app.commerce.intelligence.gateway import (
    GatewayError,
    GatewayNotFoundError,
    GatewayPermissionError,
)
from app.commerce.models import Customer
from app.commerce.schemas.care import (
    CareAskIn,
    CareAskOut,
    CareHistoryOut,
    CareOrderItemOut,
    CareOrderSummaryOut,
    CareReminderCreateIn,
    CareReminderOut,
    CareReminderUpdateIn,
    ProductCareOut,
)

router = APIRouter(prefix="/intelligence/care", tags=["post-purchase-care"])


def _handle_err(exc: Exception) -> None:
    if isinstance(exc, GatewayNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    if isinstance(exc, (GatewayPermissionError, CareConsentRequiredError)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)
        ) from exc
    if isinstance(exc, (CareValidationError, GatewayError)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    raise exc


@router.get("/orders", response_model=list[CareOrderSummaryOut])
async def api_care_orders(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[CareOrderSummaryOut]:
    return await list_customer_care_orders(db, customer)


@router.get("/orders/{order_id}/items", response_model=list[CareOrderItemOut])
async def api_care_order_items(
    order_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[CareOrderItemOut]:
    try:
        return await get_customer_order_items(db, customer, order_id)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.get("/products/{product_id}", response_model=ProductCareOut)
async def api_care_product(
    product_id: str,
    order_item_id: str | None = Query(default=None),
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ProductCareOut:
    try:
        return await get_product_care_details(
            db, customer, product_id, order_item_id=order_item_id
        )
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/ask", response_model=CareAskOut)
async def api_care_ask(
    payload: CareAskIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> CareAskOut:
    try:
        return await ask_care_question(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.get("/history", response_model=list[CareHistoryOut])
async def api_care_history(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[CareHistoryOut]:
    return await list_care_history(db, customer)


@router.get("/reminders", response_model=list[CareReminderOut])
async def api_care_reminders(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[CareReminderOut]:
    return await list_care_reminders(db, customer)


@router.post(
    "/reminders", response_model=CareReminderOut, status_code=status.HTTP_201_CREATED
)
async def api_create_care_reminder(
    payload: CareReminderCreateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> CareReminderOut:
    try:
        return await create_care_reminder(db, customer, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.patch("/reminders/{reminder_id}", response_model=CareReminderOut)
async def api_update_care_reminder(
    reminder_id: str,
    payload: CareReminderUpdateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> CareReminderOut:
    try:
        return await update_care_reminder(db, customer, reminder_id, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def api_delete_care_reminder(
    reminder_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> None:
    try:
        await delete_care_reminder(db, customer, reminder_id)
    except Exception as exc:
        _handle_err(exc)
        raise
