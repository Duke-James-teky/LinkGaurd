"""LinkGuard FastAPI application."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.metrics import metrics
from app.core.middleware import (
    CSRFMiddleware,
    MetricsMiddleware,
    SecurityHeadersMiddleware,
)
from app.db.base import Base
from app.db.session import SessionLocal, engine

logger = get_logger(__name__)


def _init_sentry() -> None:
    if not settings.sentry_dsn:
        return
    try:  # pragma: no cover - optional dependency / environment dependent
        import sentry_sdk

        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            environment=settings.environment,
            traces_sample_rate=settings.sentry_traces_sample_rate,
            send_default_pii=False,
        )
        logger.info("Sentry error reporting enabled")
    except Exception as exc:  # pragma: no cover
        logger.warning("Sentry could not be initialised: %s", exc)


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    _init_sentry()
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
        logger.info("Database schema ensured")
    if settings.seed_on_startup:
        from app.db.seed import ensure_seed_data

        # Seeding is idempotent but chatty, so a hosted database can drop the
        # connection mid-run. Retry once with a fresh pool before giving up.
        for attempt in (1, 2):
            try:
                with SessionLocal() as db:
                    ensure_seed_data(db)
                break
            except Exception as exc:  # pragma: no cover - seed safety
                engine.dispose()
                if attempt == 2:
                    logger.warning("Seed data could not be applied: %s", exc)
                else:
                    logger.warning("Seed attempt %s failed (%s); retrying", attempt, exc)
    yield


app = FastAPI(
    title="LinkGuard API",
    description=(
        "LinkGuard is a link-scanning and online-safety platform. This API powers URL and QR "
        "scanning, domain intelligence, security education, quizzes and the administrative console."
    ),
    version=settings.version,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "Accept"],
    expose_headers=["Content-Disposition"],
    max_age=600,
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(CSRFMiddleware)
app.add_middleware(MetricsMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1024)

register_exception_handlers(app)
app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {
        "name": settings.app_name,
        "version": settings.version,
        "environment": settings.environment,
        "docs": "/docs",
        "api": settings.api_v1_prefix,
    }


@app.get("/health", tags=["System"])
def health() -> dict:
    return {"status": "ok", "version": settings.version, "environment": settings.environment}


@app.get("/health/ready", tags=["System"])
def readiness() -> JSONResponse:
    database_ok = True
    detail = "ok"
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception as exc:  # pragma: no cover - environment dependent
        database_ok = False
        # The readiness route is public. Never return database driver errors,
        # which can contain hostnames, usernames or connection details.
        logger.warning("Readiness database check failed (%s).", type(exc).__name__)
        detail = "database_unavailable"
    from app.core.cache import cache

    payload = {
        "status": "ready" if database_ok else "degraded",
        "database": database_ok,
        "cache": cache.backend,
        "detail": detail,
    }
    return JSONResponse(status_code=200 if database_ok else 503, content=payload)


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics(request: Request) -> PlainTextResponse:
    if not settings.metrics_enabled:
        return PlainTextResponse("metrics disabled\n", status_code=404)
    return PlainTextResponse(metrics.render(), media_type="text/plain; version=0.0.4")
