"""Pydantic v2 schemas for product curation, similarity detection, and review approval."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class SimilarityCheckIn(BaseModel):
    department_slug: str = Field(..., min_length=1, max_length=60)
    name: str = Field(..., min_length=1, max_length=200)
    design_identity_summary: str = Field(default="", max_length=1000)
    silhouette_code: str = Field(default="", max_length=80)
    material_fingerprint: str = Field(default="", max_length=160)
    functional_purpose: str = Field(default="", max_length=200)
    exclude_product_id: str | None = None


class SimilarityMatchOut(BaseModel):
    product_id: str
    slug: str
    name: str
    score: float
    matched_dimensions: list[str]


class SimilarityReportOut(BaseModel):
    similarity_score_max: float
    threshold: float
    advisory_warning: bool
    matches: list[SimilarityMatchOut]


class CurationProductCreateIn(BaseModel):
    slug: str = Field(..., min_length=2, max_length=140)
    sku_prefix: str = Field(..., min_length=2, max_length=40)
    name: str = Field(..., min_length=2, max_length=200)
    subtitle: str = Field(default="", max_length=255)
    description: str = Field(..., min_length=2)
    price_paise: int = Field(..., ge=0)
    category_slug: str = Field(..., min_length=1, max_length=80)
    department_slug: str = Field(default="clothing", max_length=60)
    design_identity_summary: str = Field(default="", max_length=1000)
    functional_purpose: str = Field(default="", max_length=200)
    construction_signature: str = Field(default="", max_length=200)
    silhouette_code: str = Field(default="", max_length=80)
    material_fingerprint: str = Field(default="", max_length=160)


class ProductReviewIn(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    review_notes: str = Field(default="", max_length=1000)


class ProductReviewOut(BaseModel):
    product_id: str
    slug: str
    approval_status: str
    reviewer_id: str
    reviewed_at: datetime
    similarity_report: SimilarityReportOut | None = None
