"""Pydantic v2 schemas for catalog endpoints."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    description: str
    display_order: int
    department_slug: str = "clothing"
    department_name: str = "AUREN Clothing"
    product_count: int = 0


class CollectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    subtitle: str
    editorial_copy: str
    hero_image_path: str | None = None
    is_featured: bool
    display_order: int


class ProductImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    image_path: str | None = None
    alt_text: str
    color_name: str | None = None
    display_order: int
    is_primary: bool


class ProductColorOut(BaseModel):
    name: str
    hex: str


class ProductVariantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    sku: str
    color_name: str
    color_hex: str
    size: str
    stock_quantity: int
    in_stock: bool
    effective_price_paise: int


class ProductListItemOut(BaseModel):
    id: str
    slug: str
    sku_prefix: str
    name: str
    subtitle: str
    price_paise: int
    currency: str
    category_slug: str
    category_name: str
    department_slug: str = "clothing"
    department_name: str = "AUREN Clothing"
    collection_slug: str | None = None
    collection_name: str | None = None
    approval_status: str = "APPROVED"
    availability_state: Literal["AVAILABLE", "UNAVAILABLE", "INACTIVE"] = "AVAILABLE"
    image_readiness: Literal["READY", "COMING_SOON"] = "COMING_SOON"
    is_purchasable: bool = True
    is_coming_soon: bool = False
    provenance_label: str | None = None
    is_new_arrival: bool
    is_featured: bool
    in_stock: bool
    available_colors: list[ProductColorOut]
    available_sizes: list[str]
    primary_image: ProductImageOut | None = None


class ProductDetailOut(ProductListItemOut):
    description: str
    fabric_and_care: str
    fit_notes: str
    images: list[ProductImageOut]
    variants: list[ProductVariantOut]


class PaginatedProductsOut(BaseModel):
    items: list[ProductListItemOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class CollectionDetailOut(BaseModel):
    collection: CollectionOut
    products: list[ProductListItemOut]
