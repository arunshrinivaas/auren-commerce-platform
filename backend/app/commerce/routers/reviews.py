"""Customer ratings, reviews, media upload, helpful voting, reporting, and moderation endpoints."""

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.models import Customer
from app.commerce.routers.deps import (
    get_current_customer,
    get_optional_customer,
    require_roles,
)
from app.commerce.schemas.reviews import (
    FitFeedbackLiteral,
    ProductReviewOut,
    ProductReviewSummaryOut,
    ReviewCreateIn,
    ReviewMediaModerationIn,
    ReviewMediaOut,
    ReviewModerationIn,
    ReviewReportIn,
    ReviewResponseIn,
    ReviewResponseOut,
    ReviewSortLiteral,
    ReviewUpdateIn,
)
from app.commerce.services.review_service import (
    ReviewConflictError,
    ReviewError,
    ReviewForbiddenError,
    ReviewNotFoundError,
    ReviewRateLimitError,
    create_product_review,
    get_review_media_file,
    list_product_reviews,
    moderate_review,
    moderate_review_media,
    report_review,
    toggle_helpful_vote,
    update_product_review,
    upload_review_media,
    upsert_review_response,
)

router = APIRouter(tags=["reviews"])


def _handle_review_err(exc: ReviewError) -> HTTPException:
    if isinstance(exc, ReviewNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, ReviewForbiddenError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    if isinstance(exc, ReviewConflictError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, ReviewRateLimitError):
        return HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc))
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/products/{slug}/reviews", response_model=ProductReviewSummaryOut)
async def get_product_reviews(
    slug: str,
    sort: ReviewSortLiteral = Query(default="recent"),
    verified_only: bool = Query(default=False),
    rating: int | None = Query(default=None, ge=1, le=5),
    fit_feedback: FitFeedbackLiteral | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    viewer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ProductReviewSummaryOut:
    try:
        return await list_product_reviews(
            db,
            slug,
            sort=sort,
            verified_only=verified_only,
            rating=rating,
            fit_feedback=fit_feedback,
            page=page,
            page_size=page_size,
            viewer=viewer,
        )
    except ReviewError as exc:
        raise _handle_review_err(exc)


@router.post(
    "/products/{slug}/reviews",
    response_model=ProductReviewOut,
    status_code=status.HTTP_201_CREATED,
)
async def post_product_review(
    slug: str,
    payload: ReviewCreateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ProductReviewOut:
    try:
        return await create_product_review(db, slug, customer, payload)
    except ReviewError as exc:
        raise _handle_review_err(exc)


@router.patch("/reviews/{review_id}", response_model=ProductReviewOut)
async def patch_review(
    review_id: str,
    payload: ReviewUpdateIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ProductReviewOut:
    try:
        return await update_product_review(db, review_id, customer, payload)
    except ReviewError as exc:
        raise _handle_review_err(exc)


@router.post(
    "/reviews/{review_id}/media",
    response_model=ReviewMediaOut,
    status_code=status.HTTP_201_CREATED,
)
async def post_review_media(
    review_id: str,
    file: UploadFile = File(...),
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> ReviewMediaOut:
    raw = await file.read()
    try:
        return await upload_review_media(
            db, review_id, customer, raw, (file.content_type or "").lower()
        )
    except ReviewError as exc:
        raise _handle_review_err(exc)


@router.get("/review-media/{media_id}/file")
async def serve_review_media_file(
    media_id: str,
    viewer: Customer | None = Depends(get_optional_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> FileResponse:
    try:
        file_path, mime_type = await get_review_media_file(db, media_id, viewer)
        return FileResponse(path=str(file_path), media_type=mime_type)
    except ReviewError as exc:
        raise _handle_review_err(exc)


@router.post("/reviews/{review_id}/vote")
async def post_review_vote(
    review_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, int | bool]:
    try:
        return await toggle_helpful_vote(db, review_id, customer)
    except ReviewError as exc:
        raise _handle_review_err(exc)


@router.post("/reviews/{review_id}/report")
async def post_review_report(
    review_id: str,
    payload: ReviewReportIn,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, str]:
    try:
        return await report_review(db, review_id, customer, payload)
    except ReviewError as exc:
        raise _handle_review_err(exc)


@router.post("/reviews/{review_id}/response", response_model=ReviewResponseOut)
async def post_review_response(
    review_id: str,
    payload: ReviewResponseIn,
    moderator: Customer = Depends(require_roles("ADMIN", "CURATOR")),
    db: AsyncSession = Depends(get_commerce_db),
) -> ReviewResponseOut:
    try:
        return await upsert_review_response(db, review_id, moderator, payload)
    except ReviewError as exc:
        raise _handle_review_err(exc)


@router.post("/reviews/{review_id}/moderate")
async def post_moderate_review(
    review_id: str,
    payload: ReviewModerationIn,
    moderator: Customer = Depends(require_roles("ADMIN", "CURATOR")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, str]:
    try:
        return await moderate_review(db, review_id, moderator, payload)
    except ReviewError as exc:
        raise _handle_review_err(exc)


@router.post("/review-media/{media_id}/moderate")
async def post_moderate_review_media(
    media_id: str,
    payload: ReviewMediaModerationIn,
    moderator: Customer = Depends(require_roles("ADMIN", "CURATOR")),
    db: AsyncSession = Depends(get_commerce_db),
) -> dict[str, str]:
    try:
        return await moderate_review_media(db, media_id, moderator, payload)
    except ReviewError as exc:
        raise _handle_review_err(exc)
