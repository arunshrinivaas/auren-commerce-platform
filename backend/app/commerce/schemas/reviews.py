"""Pydantic v2 schemas for customer ratings, reviews, media, moderation, and responses."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

FitFeedbackLiteral = Literal["RUNS_SMALL", "TRUE_TO_SIZE", "RUNS_LARGE"]
ReportReasonLiteral = Literal["SPAM", "OFFENSIVE", "MISLEADING", "INAPPROPRIATE_MEDIA", "OTHER"]
ReviewSortLiteral = Literal["recent", "highest", "lowest", "helpful"]


class ReviewAttributesIn(BaseModel):
    quality_rating: int | None = Field(default=None, ge=1, le=5)
    fit_rating: int | None = Field(default=None, ge=1, le=5)
    comfort_rating: int | None = Field(default=None, ge=1, le=5)
    value_rating: int | None = Field(default=None, ge=1, le=5)


class ReviewCreateIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    title: str = Field(min_length=2, max_length=160)
    body: str = Field(min_length=10, max_length=4000)
    fit_feedback: FitFeedbackLiteral | None = None
    attributes: ReviewAttributesIn | None = None


class ReviewUpdateIn(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    title: str | None = Field(default=None, min_length=2, max_length=160)
    body: str | None = Field(default=None, min_length=10, max_length=4000)
    fit_feedback: FitFeedbackLiteral | None = None
    attributes: ReviewAttributesIn | None = None


class ReviewReportIn(BaseModel):
    reason: ReportReasonLiteral
    details: str = Field(default="", max_length=500)


class ReviewResponseIn(BaseModel):
    body: str = Field(min_length=3, max_length=2000)


class ReviewModerationIn(BaseModel):
    status: Literal["PUBLISHED", "HIDDEN", "REJECTED"]
    notes: str = Field(default="", max_length=500)


class ReviewMediaModerationIn(BaseModel):
    moderation_status: Literal["APPROVED", "REJECTED"]
    notes: str = Field(default="", max_length=500)


class ReviewMediaOut(BaseModel):
    id: str
    url: str
    mime_type: str
    width: int
    height: int
    moderation_status: str
    exif_stripped: bool


class ReviewResponseOut(BaseModel):
    id: str
    body: str
    created_at: datetime
    updated_at: datetime


class ReviewAttributesOut(BaseModel):
    quality_rating: int | None = None
    fit_rating: int | None = None
    comfort_rating: int | None = None
    value_rating: int | None = None
    category_ratings: dict[str, int] = Field(default_factory=dict)
    positive_themes: list[str] = Field(default_factory=list)
    complaint_themes: list[str] = Field(default_factory=list)
    quality_flags: list[str] = Field(default_factory=list)


class ProductReviewOut(BaseModel):
    id: str
    product_id: str
    customer_id: str
    author_name: str
    rating: int
    title: str
    body: str
    fit_feedback: str | None = None
    verified_purchase: bool
    status: str
    review_origin: Literal["CUSTOMER", "SYNTHETIC_DEMO"] = "CUSTOMER"
    is_demo: bool = False
    helpful_count: int
    viewer_has_voted: bool = False
    is_owner: bool = False
    attributes: ReviewAttributesOut | None = None
    media: list[ReviewMediaOut] = Field(default_factory=list)
    auren_response: ReviewResponseOut | None = None
    edited_at: datetime | None = None
    created_at: datetime


class AttributeAveragesOut(BaseModel):
    quality: float | None = None
    fit: float | None = None
    comfort: float | None = None
    value: float | None = None


class FitBreakdownOut(BaseModel):
    RUNS_SMALL: int = 0
    TRUE_TO_SIZE: int = 0
    RUNS_LARGE: int = 0


class ViewerEligibilityOut(BaseModel):
    can_review: bool
    has_reviewed: bool
    reason: str


class ProductReviewSummaryOut(BaseModel):
    product_slug: str
    is_coming_soon: bool = False
    average_rating: float | None = None
    total_reviews: int = 0
    genuine_review_average: float | None = None
    genuine_review_count: int = 0
    demo_review_average: float | None = None
    demo_review_count: int = 0
    demo_reviews_enabled: bool = False
    distribution: dict[int, int]
    attribute_averages: AttributeAveragesOut
    category_attribute_averages: dict[str, float] = Field(default_factory=dict)
    fit_breakdown: FitBreakdownOut
    viewer_eligibility: ViewerEligibilityOut | None = None
    reviews: list[ProductReviewOut]
    page: int = 1
    page_size: int = 10
    total_pages: int = 1
