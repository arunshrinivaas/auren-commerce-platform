"""Fit & Size Guidance ORM model."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.commerce.database import CommerceBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ProductFitGuide(CommerceBase):
    """Product-specific sizing system, body/garment measurement charts, and cut notes."""

    __tablename__ = "product_fit_guides"

    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    fit_classification: Mapped[str] = mapped_column(String(24), nullable=False, default="REGULAR")
    sizing_system: Mapped[str] = mapped_column(String(32), nullable=False, default="ALPHA")
    body_chart_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    garment_chart_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    measurement_instructions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    cut_and_fit_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    has_verified_garment_chart: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
