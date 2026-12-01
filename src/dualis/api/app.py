"""FastAPI application for DUALIS RAG.

Phase 0 exposes liveness and readiness probes. Query, admin and SSE routes are
added in later phases.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel, Field

from dualis import __version__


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


def create_app() -> FastAPI:
    app = FastAPI(
        title="DUALIS RAG API",
        version=__version__,
        lifespan=lifespan,
    )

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
