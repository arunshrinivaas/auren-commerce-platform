"""Pydantic schemas for administrative inventory receiving and movement ledger."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class InventoryReceiveIn(BaseModel):
    variant_id: str = Field(..., min_length=1, max_length=64)
    quantity: int = Field(..., gt=0, le=100000)
    reason: str = Field(..., min_length=3, max_length=500)
    idempotency_key: str | None = Field(default=None, max_length=128)


class InventoryMovementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    product_id: str
    variant_id: str
    sku: str
    movement_type: str
    quantity_change: int
    previous_stock_quantity: int
    resulting_stock_quantity: int
    reason: str
    actor_id: str
    idempotency_key: str | None = None
    created_at: datetime


class InventoryReceiveOut(BaseModel):
    idempotent_replay: bool
    variant_id: str
    product_id: str
    sku: str
    previous_stock_quantity: int
    resulting_stock_quantity: int
    approval_status: str
    availability_state: Literal["AVAILABLE", "UNAVAILABLE", "INACTIVE"]
    is_purchasable: bool
    movement: InventoryMovementOut


class InventoryVariantRowOut(BaseModel):
    variant_id: str
    product_id: str
    product_slug: str
    product_name: str
    department_slug: str
    department_name: str
    category_name: str
    sku: str
    color_name: str
    size: str
    stock_quantity: int
    approval_status: str
    image_readiness: Literal["READY", "COMING_SOON"]
    availability_state: Literal["AVAILABLE", "UNAVAILABLE", "INACTIVE"]
    is_purchasable: bool
    is_active: bool


class InventoryOverviewOut(BaseModel):
    variants: list[InventoryVariantRowOut]
    movements: list[InventoryMovementOut]
    total_variants: int
