"""Pydantic v2 schemas for Wishlist and Saved Collections."""

from datetime import datetime

from pydantic import BaseModel, Field


class WishlistProductOut(BaseModel):
    product_id: str
    slug: str
    name: str
    subtitle: str
    price_paise: int
    currency: str = "INR"
    category_slug: str
    category_name: str
    department_slug: str | None = None
    is_new_arrival: bool
    is_coming_soon: bool
    in_stock: bool
    primary_image_path: str | None = None
    primary_image_alt: str | None = None
    added_at: datetime


class SavedCollectionOut(BaseModel):
    id: str
    name: str
    is_default: bool
    item_count: int
    created_at: datetime
    updated_at: datetime
    items: list[WishlistProductOut] = Field(default_factory=list)


class WishlistStateOut(BaseModel):
    is_authenticated: bool
    default_count: int
    distinct_product_count: int
    collection_count: int
    saved_product_ids: list[str]
    collections: list[SavedCollectionOut]


class WishlistCountOut(BaseModel):
    default_count: int
    distinct_product_count: int
    collection_count: int


class WishlistItemMutateIn(BaseModel):
    product_id: str = Field(..., min_length=1, max_length=64)


class CollectionCreateIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)


class CollectionUpdateIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)


class WishlistMergeOut(BaseModel):
    merged_items: int
    merged_collections: int
    state: WishlistStateOut
