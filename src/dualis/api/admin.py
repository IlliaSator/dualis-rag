"""Admin endpoints (stats, reindex) — admin-token protected (§18.5)."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, Query

from dualis.api.deps import require_admin
from dualis.config.settings import Settings, get_settings
from dualis.ingestion.manifest import load_manifest
from dualis.ingestion.pipeline import IngestionPipeline
from dualis.llm.embeddings import HashingEmbedder
from dualis.storage.neo4j import Neo4jAdapter
from dualis.storage.postgres import (
    PostgresRepository,
    make_engine,
    make_sessionmaker,
)
from dualis.storage.qdrant import QdrantAdapter

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/stats")
async def stats(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    engine = make_engine(settings.database_url)
    sessionmaker = make_sessionmaker(engine)
    try:
        async with sessionmaker() as session:
            repo = PostgresRepository(session)
            total = await repo.count_chunks(settings.tenant_id)
            equipment = await repo.count_chunks(settings.tenant_id, "equipment")
            operations = await repo.count_chunks(settings.tenant_id, "operations")
            return {
                "tenant_id": settings.tenant_id,
                "total_chunks": total,
                "equipment_chunks": equipment,
                "operations_chunks": operations,
            }
    finally:
        await engine.dispose()


@router.post("/reindex", status_code=202)
async def reindex(
    manifest: str = Query(..., description="Path to handbook manifest YAML"),
    base_dir: str = Query(..., description="Directory with document files"),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    engine = make_engine(settings.database_url)
    sessionmaker = make_sessionmaker(engine)
    qdrant = QdrantAdapter(settings.qdrant_url)
    neo4j = Neo4jAdapter(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)
    try:
        async with sessionmaker() as session:
            repo = PostgresRepository(session)
            pipeline = IngestionPipeline(repo, qdrant, neo4j, HashingEmbedder(), settings.tenant_id)
            report = await pipeline.ingest(load_manifest(Path(manifest)), Path(base_dir))
            await session.commit()
            return {
                "status": report.status,
                "run_id": report.run_id,
                "documents": report.documents,
                "chunks": report.chunks,
                "errors": report.errors,
            }
    finally:
        await qdrant.close()
        await neo4j.close()
        await engine.dispose()
