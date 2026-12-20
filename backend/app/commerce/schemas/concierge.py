"""Pydantic v2 schemas for the grounded AUREN Shopping Concierge & Memory."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.commerce.schemas.discovery import ComparisonStateOut


class SessionMemory(BaseModel):
    preferred_department: str | None = Field(default=None, max_length=64)
    requested_occasion: str | None = Field(default=None, max_length=80)
    preferred_style: str | None = Field(default=None, max_length=80)
    color_preferences: list[str] = Field(default_factory=list, max_length=10)
    budget_max_paise: int | None = Field(default=None, ge=0)
    recommended_slugs: list[str] = Field(default_factory=list, max_length=20)
    comparison_slugs: list[str] = Field(default_factory=list, max_length=4)


class PendingConciergeAction(BaseModel):
    action_type: Literal["ADD_TO_WISHLIST"]
    product_id: str
    product_slug: str
    product_name: str
    confirmation_prompt: str


class ConciergeChatIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=600)
    session_id: str | None = Field(default=None, max_length=64)
    reset_session: bool = False
    department_slug: str | None = Field(default=None, max_length=40)
    in_stock_only: bool = False
    context_slug: str | None = Field(default=None, max_length=140)


class ConciergeProductCard(BaseModel):
    product_id: str
    slug: str
    name: str
    subtitle: str
    department_slug: str
    category_name: str
    price_paise: int
    currency: str = "INR"
    is_coming_soon: bool
    in_stock: bool
    available_sizes: list[str] = Field(default_factory=list)
    available_colors: list[str] = Field(default_factory=list)
    primary_image_path: str | None = None
    primary_image_alt: str | None = None


class ConciergeEvidenceOut(BaseModel):
    chunk_id: str
    product_slug: str
    doc_type: str
    title: str
    snippet: str
    score: float
    source_table: str
    source_id: str


class ConciergeChatOut(BaseModel):
    session_id: str
    answer: str
    products: list[ConciergeProductCard] = Field(default_factory=list)
    evidence: list[ConciergeEvidenceOut] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)
    comparison: ComparisonStateOut | None = None
    session_memory: SessionMemory = Field(default_factory=SessionMemory)
    pending_action: PendingConciergeAction | None = None
    grounded: bool = True
    refused: bool = False
    latency_ms: float = 0.0
    token_usage: dict[str, int] = Field(default_factory=dict)


class ConciergeMessageOut(BaseModel):
    id: str
    role: str
    content: str
    referenced_slugs: list[str] = Field(default_factory=list)
    created_at: datetime


class ConciergeSessionOut(BaseModel):
    session_id: str
    is_authenticated: bool
    expires_at: datetime
    session_memory: SessionMemory
    messages: list[ConciergeMessageOut] = Field(default_factory=list)


class ConciergePreferencesIn(BaseModel):
    consent_granted: bool
    preferred_department: str | None = Field(default=None, max_length=64)
    preferred_style: str | None = Field(default=None, max_length=80)
    preferred_occasion: str | None = Field(default=None, max_length=80)
    color_preferences: list[str] = Field(default_factory=list, max_length=10)
    budget_max_paise: int | None = Field(default=None, ge=0)


class ConciergePreferencesOut(BaseModel):
    consent_granted: bool
    preferred_department: str | None = None
    preferred_style: str | None = None
    preferred_occasion: str | None = None
    color_preferences: list[str] = Field(default_factory=list)
    budget_max_paise: int | None = None
    updated_at: datetime | None = None


class ConciergeStatusOut(BaseModel):
    rag_backend: str
    embedding_provider: str
    embedding_model: str
    concierge_provider: str
    document_count: int
    chunk_count: int
