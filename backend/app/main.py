"""FastAPI application entrypoint for ResearchLens AI."""

from contextlib import asynccontextmanager
import logging
import time
import uuid

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, request_id_ctx
from app.database.session import reset_engine

logger = logging.getLogger(__name__)


def create_app(settings_override: Settings | None = None) -> FastAPI:
    """Application factory creating a configured FastAPI instance."""
    settings = settings_override or get_settings()
    configure_logging(settings.LOG_LEVEL)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        logger.info(
            "Starting ResearchLens AI backend",
            extra={"extra_fields": {"environment": settings.APP_ENV, "version": settings.APP_VERSION}},
        )
        try:
            yield
        finally:
            from app.api.routes.conversations import (
                _cached_bm25_retriever,
                _cached_chunk_hydration_service,
                _cached_conversation_service,
                _cached_generation_provider,
            )
            from app.api.routes.embeddings import (
                _cached_embedding_service,
                _cached_vector_store,
            )

            _cached_vector_store().close()
            _cached_vector_store.cache_clear()
            _cached_embedding_service.cache_clear()
            _cached_bm25_retriever.cache_clear()
            _cached_generation_provider.cache_clear()
            _cached_conversation_service.cache_clear()
            _cached_chunk_hydration_service.cache_clear()
            reset_engine()
            logger.info("ResearchLens AI backend shutdown complete")

    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Intelligent Multi-Document Research Analysis System (Phase 1 Foundation)",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    if settings_override is not None:
        application.dependency_overrides[get_settings] = lambda: settings_override

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def request_context_middleware(request: Request, call_next) -> Response:
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        token = request_id_ctx.set(req_id)
        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
        finally:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.info(
                "HTTP request processed",
                extra={
                    "extra_fields": {
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": status_code,
                        "duration_ms": elapsed_ms,
                    }
                },
            )
            request_id_ctx.reset(token)

        response.headers["X-Request-ID"] = req_id
        return response

    register_exception_handlers(application)
    application.include_router(api_router)
    return application


app = create_app()
