"""Contact inquiry persistence service."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.models import ContactInquiry, Product, ProductEnquiry, ProductVariant
from app.commerce.schemas import (
    ContactInquiryIn,
    ContactInquiryOut,
    ProductEnquiryIn,
    ProductEnquiryOut,
)


async def create_contact_inquiry(
    session: AsyncSession, payload: ContactInquiryIn
) -> ContactInquiryOut:
    """Persist a validated client inquiry."""
    inquiry = ContactInquiry(
        name=payload.name.strip(),
        email=payload.email.strip().lower(),
        subject=payload.subject.strip(),
        message=payload.message.strip(),
        status="NEW",
    )
    session.add(inquiry)
    await session.commit()
    await session.refresh(inquiry)
    return ContactInquiryOut.model_validate(inquiry)


async def create_product_enquiry(
    session: AsyncSession, slug: str, payload: ProductEnquiryIn
) -> ProductEnquiryOut:
    """Persist a client enquiry for an unfulfilled/by-enquiry product without creating any order."""
    if not payload.consent_granted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit contact consent is required to submit an enquiry.",
        )

    product = await session.scalar(
        select(Product).where(Product.slug == slug, Product.is_active.is_(True))
    )
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    variant_id = payload.variant_id.strip() if payload.variant_id else None
    if variant_id:
        variant = await session.scalar(
            select(ProductVariant).where(
                ProductVariant.id == variant_id,
                ProductVariant.product_id == product.id,
            )
        )
        if variant is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected variant does not belong to this product.",
            )

    enquiry = ProductEnquiry(
        product_id=product.id,
        variant_id=variant_id,
        customer_name=payload.customer_name.strip(),
        customer_email=payload.customer_email.strip().lower(),
        message=payload.message.strip(),
        consent_granted=True,
        status="NEW",
    )
    session.add(enquiry)
    await session.commit()
    await session.refresh(enquiry)
    return ProductEnquiryOut.model_validate(enquiry)


async def list_product_enquiries(
    session: AsyncSession, *, limit: int = 100
) -> list[ProductEnquiryOut]:
    rows = (
        await session.scalars(
            select(ProductEnquiry)
            .order_by(ProductEnquiry.created_at.desc())
            .limit(limit)
        )
    ).all()
    return [ProductEnquiryOut.model_validate(r) for r in rows]
