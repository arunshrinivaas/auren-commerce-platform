"""Customer trust, ratings, reviews, media, moderation, and eligibility ORM models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.commerce.database import CommerceBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class ProductReview(CommerceBase):
    """Customer product review with verified-purchase, fit, and moderation tracking."""

    __tablename__ = "product_reviews"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_product_reviews_rating_range"),
        CheckConstraint("review_origin IN ('CUSTOMER', 'SYNTHETIC_DEMO')", name="ck_product_reviews_origin"),
        UniqueConstraint(
            "customer_id",
            "product_id",
            "order_item_id",
            name="uq_review_customer_product_order_item",
        ),
        Index("ix_product_reviews_product_status", "product_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    order_item_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("order_items.id", ondelete="SET NULL"), nullable=True, index=True
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    fit_feedback: Mapped[str | None] = mapped_column(String(24), nullable=True)
    verified_purchase: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PUBLISHED", index=True)
    review_origin: Mapped[str] = mapped_column(String(24), nullable=False, default="CUSTOMER", index=True)
    reviewer_display_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    helpful_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    report_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    attributes: Mapped["ReviewAttribute | None"] = relationship(
        back_populates="review", cascade="all, delete-orphan", uselist=False
    )
    media: Mapped[list["ReviewMedia"]] = relationship(
        back_populates="review", cascade="all, delete-orphan", order_by="ReviewMedia.created_at"
    )
    response: Mapped["ReviewResponse | None"] = relationship(
        back_populates="review", cascade="all, delete-orphan", uselist=False
    )


class ReviewAttribute(CommerceBase):
    """Structured sub-ratings and AI-ready extracted theme tags (read-only to LLMs)."""

    __tablename__ = "review_attributes"
    __table_args__ = (
        CheckConstraint("quality_rating IS NULL OR (quality_rating >= 1 AND quality_rating <= 5)", name="ck_rev_attr_quality"),
        CheckConstraint("fit_rating IS NULL OR (fit_rating >= 1 AND fit_rating <= 5)", name="ck_rev_attr_fit"),
        CheckConstraint("comfort_rating IS NULL OR (comfort_rating >= 1 AND comfort_rating <= 5)", name="ck_rev_attr_comfort"),
        CheckConstraint("value_rating IS NULL OR (value_rating >= 1 AND value_rating <= 5)", name="ck_rev_attr_value"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("product_reviews.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    quality_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fit_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comfort_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    value_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    category_ratings_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    positive_themes_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    complaint_themes_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    quality_flags_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")

    review: Mapped["ProductReview"] = relationship(back_populates="attributes")


class ReviewMedia(CommerceBase):
    """Customer-uploaded review photograph with EXIF-strip and moderation status."""

    __tablename__ = "review_media"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("product_reviews.id", ondelete="CASCADE"), nullable=False, index=True
    )
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hex: Mapped[str] = mapped_column(String(64), nullable=False)
    moderation_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PENDING_REVIEW", index=True
    )
    exif_stripped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    review: Mapped["ProductReview"] = relationship(back_populates="media")


class ReviewVote(CommerceBase):
    """Idempotent helpful vote on a product review."""

    __tablename__ = "review_votes"
    __table_args__ = (
        UniqueConstraint("review_id", "customer_id", name="uq_review_vote_review_customer"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("product_reviews.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    vote_type: Mapped[str] = mapped_column(String(16), nullable=False, default="HELPFUL")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ReviewReport(CommerceBase):
    """Customer report flagging a review for moderation."""

    __tablename__ = "review_reports"
    __table_args__ = (
        UniqueConstraint("review_id", "reporter_customer_id", name="uq_review_report_unique"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("product_reviews.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reporter_customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reason: Mapped[str] = mapped_column(String(40), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="OPEN")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ReviewResponse(CommerceBase):
    """Official AUREN curator/admin public response to a review."""

    __tablename__ = "review_responses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("product_reviews.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    responder_customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    review: Mapped["ProductReview"] = relationship(back_populates="response")


class ReviewEligibility(CommerceBase):
    """Tracks purchase-backed review eligibility per order item."""

    __tablename__ = "review_eligibility"
    __table_args__ = (
        UniqueConstraint("order_item_id", name="uq_review_eligibility_order_item"),
        Index("ix_review_eligibility_cust_prod", "customer_id", "product_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
    )
    order_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("order_items.id", ondelete="CASCADE"), nullable=False
    )
    is_eligible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    has_reviewed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    eligible_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ReviewAuditLog(CommerceBase):
    """Immutable audit log for review edits, moderation, media decisions, and responses."""

    __tablename__ = "review_audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("product_reviews.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
