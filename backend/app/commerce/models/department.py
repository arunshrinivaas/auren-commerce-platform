"""Department ORM model and deterministic department identifiers."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.commerce.database import CommerceBase

if TYPE_CHECKING:
    from app.commerce.models.catalog import Category, Collection, Product

CLOTHING_DEPARTMENT_ID = "11111111-1111-4111-8111-111111111101"
RITUALS_DEPARTMENT_ID = "11111111-1111-4111-8111-111111111102"
FORM_DEPARTMENT_ID = "11111111-1111-4111-8111-111111111103"
ATELIER_DEPARTMENT_ID = "11111111-1111-4111-8111-111111111104"
OBJECTS_DEPARTMENT_ID = "11111111-1111-4111-8111-111111111105"
FOOTWEAR_DEPARTMENT_ID = "11111111-1111-4111-8111-111111111106"
ACCESSORIES_DEPARTMENT_ID = "11111111-1111-4111-8111-111111111107"

DEFAULT_DEPARTMENTS = (
    {
        "id": CLOTHING_DEPARTMENT_ID,
        "slug": "clothing",
        "name": "AUREN Clothing",
        "tagline": "Architectural Menswear",
        "description": "Distinctive menswear shaped around proportion, dry-hand natural textiles, and unhurried tailoring.",
        "display_order": 1,
    },
    {
        "id": RITUALS_DEPARTMENT_ID,
        "slug": "rituals",
        "name": "AUREN Rituals",
        "tagline": "Skincare & Grooming",
        "description": "Considered botanical skincare and daily grooming formulations crafted for restraint and efficacy.",
        "display_order": 2,
    },
    {
        "id": FORM_DEPARTMENT_ID,
        "slug": "form",
        "name": "AUREN Form",
        "tagline": "Customised & Bespoke Underwear",
        "description": "Made-to-order essentials and individually patterned bespoke underwear.",
        "display_order": 3,
    },
    {
        "id": ATELIER_DEPARTMENT_ID,
        "slug": "atelier",
        "name": "AUREN Atelier",
        "tagline": "Craftsmanship & Personalisation",
        "description": "Private consultations, monogramming, and bespoke commissions.",
        "display_order": 4,
    },
    {
        "id": OBJECTS_DEPARTMENT_ID,
        "slug": "objects",
        "name": "AUREN Objects",
        "tagline": "Curated Accessories",
        "description": "Enduring leather goods, hardware, and tactile lifestyle objects.",
        "display_order": 5,
    },
    {
        "id": FOOTWEAR_DEPARTMENT_ID,
        "slug": "footwear",
        "name": "AUREN Footwear",
        "tagline": "Architectural Footwear",
        "description": "Minimalist leather sneakers, loafers, derbies, boots, and sandals shaped around clean lasts.",
        "display_order": 6,
    },
    {
        "id": ACCESSORIES_DEPARTMENT_ID,
        "slug": "accessories",
        "name": "AUREN Accessories",
        "tagline": "Jewellery, Bags, Eyewear & Objects",
        "description": "Precious metal jewellery, structured leather carry, optical eyewear, and everyday objects.",
        "display_order": 7,
    },
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class Department(CommerceBase):
    """Top-level AUREN business department."""

    __tablename__ = "departments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    slug: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    tagline: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    categories: Mapped[list["Category"]] = relationship(back_populates="department")
    collections: Mapped[list["Collection"]] = relationship(back_populates="department")
    products: Mapped[list["Product"]] = relationship(back_populates="department")
