"""FastAPI application for DUALIS RAG.

Phase 0 exposes liveness and readiness probes. Query, admin and SSE routes are
added in later phases.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from dualis import __version__
from dualis.api.admin import router as admin_router
from dualis.api.feedback import router as feedback_router
from dualis.api.middleware import (
    IdempotencyMiddleware,
    RateLimiter,
    RateLimitMiddleware,
    TraceMiddleware,
)
from dualis.api.query import DepsProvider, create_query_router
from dualis.config.settings import get_settings
from dualis.contracts.errors import ProblemDetail
from dualis.orchestrator.deps import OrchestratorDeps


class LiveResponse(BaseModel):
    """Liveness probe payload."""

    status: str = Field(examples=["ok"])
    version: str


class ReadyResponse(BaseModel):
    """Readiness probe payload with per-dependency checks."""

    status: str = Field(examples=["ok", "degraded"])
    checks: dict[str, str] = Field(default_factory=dict)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan. Resource pools are wired in later phases."""
    yield


@lru_cache(maxsize=1)
def _default_deps_provider() -> DepsProvider:
    from dualis.config.settings import get_settings
    from dualis.orchestrator.factory import build_deps
    from dualis.storage.postgres import make_engine, make_sessionmaker

    settings = get_settings()
    engine = make_engine(settings.database_url)
    sessionmaker = make_sessionmaker(engine)

    async def provider() -> OrchestratorDeps:
        session = sessionmaker()
        return await build_deps(settings, session)

    return provider


def create_app(deps_provider: DepsProvider | None = None) -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="DUALIS RAG API",
        version=__version__,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins.split(","),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(TraceMiddleware)
    app.add_middleware(RateLimitMiddleware, limiter=RateLimiter(settings.rate_limit_per_minute))
    app.add_middleware(IdempotencyMiddleware, ttl_seconds=settings.idempotency_ttl_seconds)

    @app.exception_handler(Exception)
    async def problem_handler(request: Request, exc: Exception) -> JSONResponse:
        problem = ProblemDetail(
            title="Internal Server Error",
            status=500,
            detail=str(exc),
            trace_id=getattr(request.state, "trace_id", ""),
        )
        return JSONResponse(status_code=500, content=problem.model_dump())

    app.include_router(create_query_router(deps_provider or _default_deps_provider()))
    app.include_router(feedback_router)
    app.include_router(admin_router)

    @app.get("/metrics", include_in_schema=False)
    async def metrics() -> Response:
        from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

        from dualis.api.metrics import registry

        return Response(content=generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    @app.get("/health/live", response_model=LiveResponse, tags=["health"])
    async def live() -> LiveResponse:
        return LiveResponse(status="ok", version=__version__)

    @app.get("/health/ready", response_model=ReadyResponse, tags=["health"])
    async def ready() -> ReadyResponse:
        # Phase 0: no external dependencies are wired yet, so the service is
        # ready as soon as the process is up. Later phases add real checks
        # (Postgres, Redis, Qdrant, Neo4j) without changing this contract.
        return ReadyResponse(status="ok", checks={})

    return app


app = create_app()
