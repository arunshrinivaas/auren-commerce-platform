"""Pydantic v2 schemas for checkout and order endpoints."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class AddressSnapshotIn(BaseModel):
    recipient_name: str = Field(..., min_length=1, max_length=160)
    line1: str = Field(..., min_length=1, max_length=255)
    line2: str | None = Field(default=None, max_length=255)
    city: str = Field(..., min_length=1, max_length=100)
    state: str = Field(..., min_length=1, max_length=100)
    postal_code: str = Field(..., min_length=3, max_length=20)
    country: str = Field(default="IN", min_length=2, max_length=2)
    phone: str | None = Field(default=None, max_length=30)


DemoFaultLiteral = Literal[
    "payment_failed",
    "payment_pending",
    "order_creation_failed",
    "inventory_reservation_failed",
    "shipment_creation_failed",
    "duplicate_payment_event",
]


class CheckoutIn(BaseModel):
    email: EmailStr
    shipping_address: AddressSnapshotIn
    billing_address: AddressSnapshotIn | None = None
    shipping_method: Literal["Standard", "Express"] = "Standard"
    simulate_payment: bool = True
    confirm_reprice: bool = False
    demo_fault: DemoFaultLiteral | None = None


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    variant_id: str | None = None
    configuration_id: str | None = None
    fulfillment_mode: str = "READY_TO_WEAR"
    fulfilment_status: str = "PROCESSING"
    delivered_at: datetime | None = None
    eligible_for_wardrobe: bool = False
    product_name: str
    variant_label: str
    sku: str
    quantity: int
    unit_price_paise: int
    line_total_paise: int
    pricing_version: int | None = None
    price_breakdown: dict[str, Any] | None = None
    configuration_snapshot: dict[str, Any] | None = None
    production_code: str | None = None
    manufacturing_status: str | None = None


class OrderOut(BaseModel):
    id: str
    order_number: str
    email: EmailStr
    status: str
    payment_status: str
    is_simulated_payment: bool
    payment_notice: str
    currency: str
    subtotal_paise: int
    shipping_paise: int
    tax_paise: int
    total_paise: int
    shipping_method: str
    shipping_address: AddressSnapshotIn
    billing_address: AddressSnapshotIn | None = None
    created_at: datetime
    items: list[OrderItemOut]
    receipt_token: str | None = None


FulfilmentStatusLiteral = Literal[
    "PROCESSING",
    "SHIPPED",
    "DELIVERED",
    "CANCELLED",
    "RETURNED",
    "REFUNDED",
]


class OrderFulfilmentUpdateIn(BaseModel):
    fulfilment_status: FulfilmentStatusLiteral
    order_item_id: str | None = None
    reason: str = Field(default="", max_length=240)
    demo_fault: DemoFaultLiteral | None = None
