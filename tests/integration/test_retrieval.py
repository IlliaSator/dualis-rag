"""Integration test for retrieval (requires a running stack).

Skips automatically when services are unreachable. Ingests the demo corpus into a
fresh tenant, then verifies ranked evidence with provenance from both handbooks.
"""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path

import pytest
from neo4j import AsyncGraphDatabase
from qdrant_client import AsyncQdrantClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from dualis.config.settings import get_settings
from dualis.graph import GraphLinker
from dualis.ingestion.manifest import load_manifest
from dualis.ingestion.pipeline import IngestionPipeline
from dualis.llm.embeddings import HashingEmbedder
from dualis.retrieval.analysis import QueryAnalyzer
from dualis.retrieval.rerank import MMRReranker
from dualis.retrieval.retriever import RetrievalPipeline
from dualis.storage.neo4j import Neo4jAdapter
from dualis.storage.postgres import (
    PostgresRepository,
    create_schema,
    make_sessionmaker,
)
from dualis.storage.qdrant import QdrantAdapter

DEMO = Path(__file__).parent.parent.parent / "data" / "demo"


def _services_available() -> bool:
    async def _check() -> bool:
        s = get_settings()
        try:
            pg = create_async_engine(s.database_url)
            async with pg.connect() as conn:
                await conn.execute(text("SELECT 1"))
            await pg.dispose()
            q = AsyncQdrantClient(url=s.qdrant_url, check_compatibility=False)
            await q.collection_exists("__probe__")
            await q.close()
            n = AsyncGraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))
            await n.verify_connectivity()
            await n.close()
            return True
        except Exception:
            return False

    return asyncio.run(_check())


pytestmark = pytest.mark.skipif(not _services_available(), reason="stack not reachable")


async def test_search_returns_provenance_from_both_handbooks() -> None:
    s = get_settings()
    tenant = f"ret-{uuid.uuid4().hex[:8]}"
    run_id = f"run-{uuid.uuid4().hex[:8]}"
    engine = create_async_engine(s.database_url)
    await create_schema(engine)
    sessionmaker = make_sessionmaker(engine)
    qdrant = QdrantAdapter(s.qdrant_url)
    neo4j = Neo4jAdapter(s.neo4j_uri, s.neo4j_user, s.neo4j_password)
    await neo4j.create_constraints()
    embedder = HashingEmbedder()
    try:
        async with sessionmaker() as session:
            repo = PostgresRepository(session)
            ingester = IngestionPipeline(repo, qdrant, neo4j, embedder, tenant)
            await ingester.ingest(
                load_manifest(DEMO / "manifest.equipment.yaml"), DEMO / "equipment", run_id=run_id
            )
            await ingester.ingest(
                load_manifest(DEMO / "manifest.operations.yaml"), DEMO / "operations", run_id=run_id
            )
            await session.commit()

            graph_linker = GraphLinker(neo4j, repo, tenant)
            pipeline = RetrievalPipeline(
                repo,
                qdrant,
                embedder,
                MMRReranker(embedder=embedder),
                tenant,
                graph_linker=graph_linker,
            )

            r1 = await pipeline.retrieve(QueryAnalyzer().analyze("maximum temperature N-204"))
            assert r1.evidence
            top = r1.evidence[0]
            assert top.doc_id
            assert top.section_path
            assert top.content_hash
            assert top.source_uri

            r2 = await pipeline.retrieve(QueryAnalyzer().analyze("repair F-204 permit required"))
            handbooks = {e.handbook_id for e in r2.evidence}
            assert "equipment" in handbooks
            assert "operations" in handbooks
            assert r2.context.token_count > 0
            assert r2.trace.index_snapshot
            # Graph/fact evidence is attached for cross-handbook queries.
            assert r2.trace.facts_used > 0
    finally:
        async with sessionmaker() as session:
            for table in (
                "chunks",
                "documents",
                "sections",
                "index_registry",
                "ingestion_runs",
                "handbooks",
            ):
                await session.execute(
                    text(f"DELETE FROM {table} WHERE tenant_id = :t"), {"t": tenant}
                )
            await session.execute(
                text("DELETE FROM ingestion_errors WHERE run_id = :r"), {"r": run_id}
            )
            await session.execute(text("DELETE FROM tenants WHERE id = :t"), {"t": tenant})
            await session.commit()
        async with neo4j._driver.session() as session:
            await session.run("MATCH (n) WHERE n.tenant_id=$t DETACH DELETE n", t=tenant)
        await qdrant.close()
        await neo4j.close()
        await engine.dispose()
