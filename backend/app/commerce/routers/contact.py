"""Contact and product enquiry endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import require_roles
from app.commerce.schemas import (
    ContactInquiryIn,
    ContactInquiryOut,
    ProductEnquiryIn,
    ProductEnquiryOut,
)
from app.commerce.services.inquiry_service import (
    create_contact_inquiry,
    create_product_enquiry,
    list_product_enquiries,
)

router = APIRouter(tags=["contact"])


@router.post(
    "/contact",
    response_model=ContactInquiryOut,
    status_code=status.HTTP_201_CREATED,
)
async def submit_contact_inquiry(
    payload: ContactInquiryIn,
    db: AsyncSession = Depends(get_commerce_db),
) -> ContactInquiryOut:
    """Validate and persist a client service inquiry."""
    return await create_contact_inquiry(db, payload)


@router.post(
    "/products/{slug}/enquire",
    response_model=ProductEnquiryOut,
    status_code=status.HTTP_201_CREATED,
)
async def submit_product_enquiry(
    slug: str,
    payload: ProductEnquiryIn,
    db: AsyncSession = Depends(get_commerce_db),
) -> ProductEnquiryOut:
    """Record a client enquiry for a by-enquiry product without creating an order."""
    return await create_product_enquiry(db, slug, payload)


@router.get("/admin/enquiries", response_model=list[ProductEnquiryOut])
async def admin_list_enquiries(
    _staff: Customer = Depends(require_roles("ADMIN", "CURATOR")),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[ProductEnquiryOut]:
    """List product enquiries for authorised staff."""
    return await list_product_enquiries(db)
