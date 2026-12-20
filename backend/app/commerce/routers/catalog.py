"""Catalog endpoints for categories, collections, and products."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.schemas import (
    CategoryOut,
    CollectionDetailOut,
    CollectionOut,
    PaginatedProductsOut,
    ProductDetailOut,
)
from app.commerce.services.catalog_service import (
    ResourceNotFoundError,
    get_collection_by_slug,
    get_product_by_slug,
    list_categories,
    list_collections,
    list_products,
)

router = APIRouter(tags=["catalog"])


@router.get("/categories", response_model=list[CategoryOut])
async def get_categories(
    department: str | None = Query(default=None),
    db: AsyncSession = Depends(get_commerce_db),
) -> list[CategoryOut]:
    """List categories with active product counts, optionally filtered by department."""
    return await list_categories(db, department=department)


@router.get("/collections", response_model=list[CollectionOut])
async def get_collections(
    db: AsyncSession = Depends(get_commerce_db),
) -> list[CollectionOut]:
    """List all AUREN editorial collections."""
    return await list_collections(db)


@router.get("/collections/{slug}", response_model=CollectionDetailOut)
async def get_collection(
    slug: str,
    db: AsyncSession = Depends(get_commerce_db),
) -> CollectionDetailOut:
    """Retrieve collection details and its products."""
    try:
        return await get_collection_by_slug(db, slug)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/products", response_model=PaginatedProductsOut)
async def get_products(
    department: str | None = Query(default=None),
    category: str | None = Query(default=None),
    collection: str | None = Query(default=None),
    new_arrival: bool | None = Query(default=None),
    ready_to_ship: bool | None = Query(default=None),
    size: str | None = Query(default=None),
    color: str | None = Query(default=None),
    q: str | None = Query(default=None, max_length=100),
    sort: Literal["newest", "price_asc", "price_desc"] = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    db: AsyncSession = Depends(get_commerce_db),
) -> PaginatedProductsOut:
    """List products with filtering, search, sorting, and pagination."""
    return await list_products(
        db,
        department=department,
        category=category,
        collection=collection,
        new_arrival=new_arrival,
        ready_to_ship=ready_to_ship,
        size=size,
        color=color,
        q=q,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/products/{slug}", response_model=ProductDetailOut)
async def get_product(
    slug: str,
    db: AsyncSession = Depends(get_commerce_db),
) -> ProductDetailOut:
    """Retrieve full product details, images, and variant stock."""
    try:
        return await get_product_by_slug(db, slug)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
