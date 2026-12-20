"""FastAPI router for Milestone 14.5 Autonomous Commerce Workflows."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.intelligence.gateway import (
    GatewayConflictError,
    GatewayNotFoundError,
    GatewayPermissionError,
)
from app.commerce.intelligence.workflows import (
    approve_and_execute_workflow,
    cancel_workflow,
    create_workflow,
    get_workflow,
    list_workflows,
    reject_workflow,
    resume_workflow,
)
from app.commerce.models import Customer
from app.commerce.routers.deps import get_current_customer
from app.commerce.schemas.workflow import (
    WorkflowApproveIn,
    WorkflowCreateIn,
    WorkflowOut,
    WorkflowRejectIn,
)

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _handle_err(exc: Exception) -> None:
    if isinstance(exc, GatewayNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    if isinstance(exc, GatewayPermissionError):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)
        ) from exc
    if isinstance(exc, GatewayConflictError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    raise exc


@router.post("", response_model=WorkflowOut, status_code=status.HTTP_201_CREATED)
async def api_create_workflow(
    payload: WorkflowCreateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WorkflowOut:
    return await create_workflow(db, customer, payload)


@router.get("", response_model=list[WorkflowOut])
async def api_list_workflows(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[WorkflowOut]:
    return await list_workflows(db, customer)


@router.get("/{workflow_id}", response_model=WorkflowOut)
async def api_get_workflow(
    workflow_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WorkflowOut:
    try:
        return await get_workflow(db, customer, workflow_id)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/{workflow_id}/approve", response_model=WorkflowOut)
async def api_approve_workflow(
    workflow_id: str,
    payload: WorkflowApproveIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WorkflowOut:
    try:
        return await approve_and_execute_workflow(db, customer, workflow_id, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/{workflow_id}/reject", response_model=WorkflowOut)
async def api_reject_workflow(
    workflow_id: str,
    payload: WorkflowRejectIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WorkflowOut:
    try:
        return await reject_workflow(db, customer, workflow_id, payload)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/{workflow_id}/cancel", response_model=WorkflowOut)
async def api_cancel_workflow(
    workflow_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WorkflowOut:
    try:
        return await cancel_workflow(db, customer, workflow_id)
    except Exception as exc:
        _handle_err(exc)
        raise


@router.post("/{workflow_id}/resume", response_model=WorkflowOut)
async def api_resume_workflow(
    workflow_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> WorkflowOut:
    try:
        return await resume_workflow(db, customer, workflow_id)
    except Exception as exc:
        _handle_err(exc)
        raise
