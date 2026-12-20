"""Curator and administrator product differentiation and approval endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import require_roles
from app.commerce.schemas.curation import (
    CurationProductCreateIn,
    ProductReviewIn,
    ProductReviewOut,
    SimilarityCheckIn,
    SimilarityReportOut,
)
from app.commerce.services.curation_service import (
    CurationError,
    check_product_similarity,
    create_draft_product,
    review_product,
)

router = APIRouter(tags=["curation"])


@router.post(
    "/curation/products/similarity-check",
    response_model=SimilarityReportOut,
)
async def run_similarity_check(
    payload: SimilarityCheckIn,
    _curator: Customer = Depends(require_roles("CURATOR", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> SimilarityReportOut:
    try:
        return await check_product_similarity(db, payload)
    except CurationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post(
    "/curation/products",
    status_code=status.HTTP_201_CREATED,
)
async def submit_draft_product(
    payload: CurationProductCreateIn,
    _curator: Customer = Depends(require_roles("CURATOR", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict:
    try:
        product, report = await create_draft_product(db, payload)
        return {
            "product_id": product.id,
            "slug": product.slug,
            "approval_status": product.approval_status,
            "similarity_report": report.model_dump(),
        }
    except CurationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post(
    "/curation/products/{product_id}/review",
    response_model=ProductReviewOut,
)
async def review_draft_product(
    product_id: str,
    payload: ProductReviewIn,
    curator: Customer = Depends(require_roles("CURATOR", "ADMIN")),
    db: AsyncSession = Depends(get_commerce_db),
) -> ProductReviewOut:
    try:
        return await review_product(
            db,
            product_id=product_id,
            reviewer_id=curator.id,
            payload=payload,
        )
    except CurationError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
