"""Pydantic v2 schemas for shopping cart endpoints."""

from pydantic import BaseModel, Field, model_validator


class CartItemAddIn(BaseModel):
    variant_id: str | None = Field(default=None, min_length=1, max_length=64)
    configuration_id: str | None = Field(default=None, min_length=1, max_length=64)
    quantity: int = Field(1, ge=1, le=20)

    @model_validator(mode="after")
    def _validate_xor(self) -> "CartItemAddIn":
        has_v = bool(self.variant_id)
        has_c = bool(self.configuration_id)
        if has_v == has_c:
            raise ValueError("Provide exactly one of variant_id or configuration_id.")
        return self


class CartItemUpdateIn(BaseModel):
    quantity: int = Field(..., ge=0, le=20)


class CartItemOut(BaseModel):
    id: str
    variant_id: str | None = None
    configuration_id: str | None = None
    fulfillment_mode: str = "READY_TO_WEAR"
    sku: str
    product_id: str
    product_slug: str
    product_name: str
    color_name: str
    color_hex: str
    size: str
    quantity: int
    unit_price_paise: int
    line_total_paise: int
    available_stock: int
    image_path: str | None = None
    image_alt: str = ""
    configuration_summary: str | None = None


class CartOut(BaseModel):
    id: str
    session_token: str
    currency: str
    items: list[CartItemOut]
    item_count: int
    subtotal_paise: int
    shipping_paise: int
    free_shipping_threshold_paise: int
    total_paise: int
