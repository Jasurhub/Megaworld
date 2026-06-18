from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
import uuid

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import close_db, get_engine, get_session_factory
from app.core.redis import close_redis, get_redis_pool
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging

logger = structlog.get_logger(__name__)


# ── Lifespan ───────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_logging()
    logger.info("app.startup", env=settings.ENVIRONMENT, version=settings.APP_VERSION)

    # Initialise DB engine (validates connection pool)
    get_engine()
    get_session_factory()

    # Initialise Redis pool
    get_redis_pool()
    logger.info("app.ready")
    yield

    await close_db()
    await close_redis()
    logger.info("app.shutdown")


# ── App factory ────────────────────────────────────────────────────────────────


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/api/docs" if settings.DEBUG else None,
        redoc_url="/api/redoc" if settings.DEBUG else None,
        openapi_url="/api/openapi.json" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    # ── CORS ───────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(o) for o in settings.CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Request-ID middleware ──────────────────────────────────────────────────
    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # ── Exception handlers ─────────────────────────────────────────────────────
    register_exception_handlers(app)

    # ── Routers ────────────────────────────────────────────────────────────────
    from app.api.v1.routers import auth, users, groups, subjects, tests, analytics
    app.include_router(auth.router,     prefix="/api/v1")
    app.include_router(users.router,    prefix="/api/v1")
    app.include_router(groups.router,   prefix="/api/v1")
    app.include_router(subjects.router, prefix="/api/v1")
    app.include_router(tests.router,    prefix="/api/v1")
    app.include_router(analytics.router,prefix="/api/v1")

    # ── Health check ───────────────────────────────────────────────────────────
    @app.get("/api/v1/health", tags=["meta"], include_in_schema=False)
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok", "version": settings.APP_VERSION})

    return app


app = create_app()
