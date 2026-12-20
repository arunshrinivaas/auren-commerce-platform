"""Pydantic v2 schemas for AUREN 18.5 Product Intelligence & Structured Provenance."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

AttributeProvenanceLiteral = Literal[
    "VERIFIED_PRODUCT_DATA",
    "BRAND_EDITORIAL",
    "ESTIMATED_PROPOSED",
    "MISSING_UNCONFIRMED",
]


class ProductAttributeOut(BaseModel):
    key: str
    label: str
    value: str | None = None
    provenance: AttributeProvenanceLiteral
    note: str | None = None


class RelatedProductSummaryOut(BaseModel):
    id: str
    slug: str
    name: str
    department: str
    category: str
    price_paise: int
    is_purchasable: bool
    is_enquiry_only: bool
    image_url: str | None = None
    compatibility_reason: str


class ProvenanceCountsOut(BaseModel):
    verified_product_data: int = 0
    brand_editorial: int = 0
    estimated_proposed: int = 0
    missing_unconfirmed: int = 0


class ProductIntelligenceOut(BaseModel):
    product_id: str
    product_slug: str
    product_name: str
    department_slug: str
    department_name: str
    category_slug: str
    category_name: str
    price_paise: int
    is_purchasable: bool
    is_enquiry_only: bool
    availability_label: str
    product_story: ProductAttributeOut
    design_and_construction: ProductAttributeOut
    materials_and_composition: ProductAttributeOut
    fit_and_sizing_guidance: ProductAttributeOut
    care_guidance: ProductAttributeOut
    occasions_and_seasons: list[str] = Field(default_factory=list)
    styling_notes: str
    warnings_and_storage: ProductAttributeOut | None = None
    customisation_options: ProductAttributeOut | None = None
    attributes: list[ProductAttributeOut] = Field(default_factory=list)
    provenance_summary: ProvenanceCountsOut
    related_products: list[RelatedProductSummaryOut] = Field(default_factory=list)


class ProductCompareIn(BaseModel):
    product_slugs: list[str] = Field(..., min_length=1, max_length=4)


class ProductCompareOut(BaseModel):
    products: list[ProductIntelligenceOut]
