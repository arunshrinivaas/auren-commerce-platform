"""Pydantic v2 schemas for Recently Viewed and Product Comparison."""

from datetime import datetime

from pydantic import BaseModel, Field


class DiscoveryProductOut(BaseModel):
    product_id: str
    slug: str
    name: str
    subtitle: str
    price_paise: int
    currency: str = "INR"
    category_slug: str
    category_name: str
    department_slug: str
    is_new_arrival: bool
    is_coming_soon: bool
    in_stock: bool
    primary_image_path: str | None = None
    primary_image_alt: str | None = None
    viewed_at: datetime | None = None


class RecentlyViewedStateOut(BaseModel):
    is_authenticated: bool
    count: int
    items: list[DiscoveryProductOut] = Field(default_factory=list)


class RecentlyViewedRecordIn(BaseModel):
    product_id: str = Field(..., min_length=1, max_length=64)


class ComparisonAttributeRowOut(BaseModel):
    key: str
    label: str
    values: dict[str, str]
    has_differences: bool = False


class ComparisonProductOut(DiscoveryProductOut):
    available_sizes: list[str] = Field(default_factory=list)
    available_colors: list[str] = Field(default_factory=list)
    availability_label: str


class ComparisonStateOut(BaseModel):
    is_authenticated: bool
    count: int
    max_items: int = 4
    department_mode: str
    items: list[ComparisonProductOut] = Field(default_factory=list)
    rows: list[ComparisonAttributeRowOut] = Field(default_factory=list)


class ComparisonMutateIn(BaseModel):
    product_id: str = Field(..., min_length=1, max_length=64)


class DiscoveryMergeOut(BaseModel):
    merged_recently_viewed: int
    merged_comparison: int
