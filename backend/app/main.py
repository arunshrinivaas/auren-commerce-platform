"""FastAPI entrypoint for the AUREN menswear commerce API."""

import json
import logging
import re
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.commerce.database import engine, init_commerce_db
from app.commerce.routers import api_v1_router
from app.core.config import get_settings

logger = logging.getLogger("auren.api")
_CORR_RE = re.compile(r"^[A-Za-z0-9._-]{8,64}$")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize commerce DB on startup and dispose engine cleanly on shutdown."""
    cfg = get_settings()
    await init_commerce_db()
    if cfg.recon_kafka_enabled:
        from app.commerce.services.outbox_service import auren_outbox_publisher

        await auren_outbox_publisher.start()
    try:
        yield
    finally:
        if cfg.recon_kafka_enabled:
            from app.commerce.services.outbox_service import auren_outbox_publisher

            await auren_outbox_publisher.stop()
        from app.commerce.intelligence.reconstruction_engine import shutdown_reconstruction_worker

        await shutdown_reconstruction_worker()
        await engine.dispose()


def create_app() -> FastAPI:
    """Construct and configure the AUREN commerce FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title="AUREN Commerce API",
        version="1.0.0",
        description="Backend API for AUREN contemporary menswear platform.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[
            "X-Cart-Session",
            "X-Wishlist-Session",
            "X-Discovery-Session",
            "X-Concierge-Session",
            "X-Correlation-ID",
        ],
    )

    @app.middleware("http")
    async def _correlation_and_logging_middleware(request: Request, call_next):
        incoming_corr = (request.headers.get("X-Correlation-ID") or "").strip()
        corr_id = (
            incoming_corr if _CORR_RE.match(incoming_corr) else str(uuid.uuid4())
        )
        request.state.correlation_id = corr_id
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Correlation-ID"] = corr_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if settings.environment.lower() == "production":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "correlation_id": corr_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                }
            )
        )
        return response

    @app.exception_handler(HTTPException)
    async def _http_exception_handler(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        corr_id = getattr(request.state, "correlation_id", None)
        headers = dict(exc.headers or {})
        if corr_id:
            headers["X-Correlation-ID"] = corr_id
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "correlation_id": corr_id},
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        corr_id = getattr(request.state, "correlation_id", None)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "detail": "Request validation failed.",
                "errors": exc.errors(),
                "correlation_id": corr_id,
            },
            headers={"X-Correlation-ID": corr_id} if corr_id else None,
        )

    @app.exception_handler(Exception)
    async def _unhandled_exception_handler(
        request: Request, _exc: Exception
    ) -> JSONResponse:
        # Never expose internal stack traces or secrets to clients.
        corr_id = getattr(request.state, "correlation_id", None)
        logger.error(
            json.dumps(
                {
                    "event": "unhandled_exception",
                    "correlation_id": corr_id,
                    "method": request.method,
                    "path": request.url.path,
                }
            )
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "An unexpected internal error occurred.",
                "correlation_id": corr_id,
            },
            headers={"X-Correlation-ID": corr_id} if corr_id else None,
        )

    app.include_router(api_v1_router)
    return app


app = create_app()
