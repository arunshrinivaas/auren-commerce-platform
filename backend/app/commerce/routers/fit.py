"""Public and authenticated Fit & Size Guidance endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import get_optional_customer
from app.commerce.schemas.fit import (
    FitRecommendationIn,
    FitRecommendationOut,
    ProductFitGuideOut,
)
from app.commerce.services.fit_service import (
    FitConsentRequiredError,
    FitGuideNotFoundError,
    get_product_fit_guide,
    recommend_fit,
)

router = APIRouter(tags=["fit"])


@router.get("/products/{slug}/fit-guide", response_model=ProductFitGuideOut)
async def get_fit_guide(
    slug: str,
    db: AsyncSession = Depends(get_commerce_db),
) -> ProductFitGuideOut:
    """Return category/product-specific sizing chart, instructions, and verified review fit consensus."""
    try:
        return await get_product_fit_guide(db, slug)
    except FitGuideNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/products/{slug}/fit-recommendation", response_model=FitRecommendationOut)
async def post_fit_recommendation(
    slug: str,
    payload: FitRecommendationIn,
    customer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> FitRecommendationOut:
    """Compute a deterministic size recommendation from voluntary or consented saved measurements."""
    try:
        return await recommend_fit(db, slug, payload, customer=customer)
    except FitGuideNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except FitConsentRequiredError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
