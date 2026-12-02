"""Worker entry point: run a handbook reindex (one-shot) from env config.

Configured via DUALIS_MANIFEST and DUALIS_BASE_DIR (defaults point at the demo
equipment handbook). Reuses the ingestion pipeline; no query-path work here.
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from dualis.config.settings import get_settings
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


async def reindex(manifest_path: str, base_dir: str) -> None:
    settings = get_settings()
    engine = make_engine(settings.database_url)
    sessionmaker = make_sessionmaker(engine)
    qdrant = QdrantAdapter(settings.qdrant_url)
    neo4j = Neo4jAdapter(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)
    try:
        async with sessionmaker() as session:
            repo = PostgresRepository(session)
            pipeline = IngestionPipeline(repo, qdrant, neo4j, HashingEmbedder(), settings.tenant_id)
            report = await pipeline.ingest(load_manifest(Path(manifest_path)), Path(base_dir))
            await session.commit()
            print(
                f"worker reindex status={report.status} chunks={report.chunks} errors={report.errors}"
            )
    finally:
        await qdrant.close()
        await neo4j.close()
        await engine.dispose()


def main() -> None:
    manifest = os.environ.get("DUALIS_MANIFEST", "data/demo/manifest.equipment.yaml")
    base_dir = os.environ.get("DUALIS_BASE_DIR", "data/demo/equipment")
    asyncio.run(reindex(manifest, base_dir))


if __name__ == "__main__":
    main()
