"""Health and readiness routers for AUREN commerce API."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.commerce.database import get_commerce_db
from app.commerce.infra.redis_client import RedisCacheClient
from app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_commerce_db)) -> dict[str, str]:
    """Liveness check verifying API and basic database connectivity."""
    await db.execute(text("SELECT 1"))
    settings = get_settings()
    return {
        "status": "ok",
        "service": "auren-commerce",
        "currency": settings.currency,
    }


@router.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_commerce_db)) -> dict[str, str]:
    """Readiness check verifying DB connectivity, schema readiness, Redis, and config."""
    schema_version = "orm-metadata"
    settings = get_settings()
    bind = getattr(db, "bind", None)
    dialect_name = bind.dialect.name if bind is not None else "sqlite"

    try:
        await db.execute(text("SELECT 1"))
        if dialect_name == "sqlite":
            has_mig_table = (
                await db.execute(
                    text(
                        "SELECT name FROM sqlite_master "
                        "WHERE type='table' AND name='schema_migrations'"
                    )
                )
            ).scalar_one_or_none()
            if has_mig_table is not None:
                mig = (
                    await db.execute(
                        text(
                            "SELECT version FROM schema_migrations "
                            "WHERE version = '022_autonomous_workflows'"
                        )
                    )
                ).scalar_one_or_none()
                if mig is None:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="Database migrations are not up to date.",
                    )
                schema_version = str(mig)
        else:
            has_mig_table = (
                await db.execute(text("SELECT to_regclass('public.schema_migrations')"))
            ).scalar_one_or_none()
            if has_mig_table is not None:
                mig = (
                    await db.execute(
                        text(
                            "SELECT version FROM schema_migrations "
                            "WHERE version = '022_autonomous_workflows'"
                        )
                    )
                ).scalar_one_or_none()
                if mig is None:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="Database migrations are not up to date.",
                    )
                schema_version = str(mig)
            else:
                has_products = (
                    await db.execute(text("SELECT to_regclass('public.products')"))
                ).scalar_one_or_none()
                if has_products is None:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="Database schema is not initialized.",
                    )

        redis_health = await RedisCacheClient().health_check()
        if redis_health.get("status") == "degraded":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Redis is configured but unreachable.",
            )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service is not ready.",
        )

    return {
        "status": "ready",
        "service": "auren-commerce",
        "environment": settings.environment,
        "database_dialect": dialect_name,
        "schema_version": schema_version,
        "redis": redis_health.get("mode", "unknown"),
    }
