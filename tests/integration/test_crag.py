"""Integration test for CRAG on the live stack (requires services).

Skips when services are unreachable. Ingests the demo corpus, fetches the real
maintenance_interval facts for N-204, and verifies the 500h/250h conflict is
detected and answered with a conflict block.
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
from dualis.contracts.common import FactType, HandbookId, Locale
from dualis.contracts.facts import Fact
from dualis.crag import CragPipeline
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


def _to_fact(row: dict, tenant: str) -> Fact:
    return Fact(
        fact_id=row["id"],
        tenant_id=tenant,
        handbook_id=HandbookId(row["handbook_id"]),
        fact_type=FactType(row["fact_type"]),
        subject_id="n-204",
        predicate=row["predicate"],
        value_text=row["value_text"] or "",
        value_number=row["value_number"],
        unit=row["unit"],
        unit_normalized=row["unit"],
        value_normalized=row["value_number"],
        conditions="",
        confidence=row["confidence"] or 0.0,
        extractor_version="1.0.0",
        source_chunk_id=row["chunk_id"] or "",
    )


async def test_crag_detects_real_interval_conflict() -> None:
    s = get_settings()
    tenant = f"crag-{uuid.uuid4().hex[:8]}"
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

            analysis = QueryAnalyzer().analyze("maintenance interval N-204", Locale.en)
            retriever = RetrievalPipeline(
                repo,
                qdrant,
                embedder,
                MMRReranker(embedder=embedder),
                tenant,
                graph_linker=GraphLinker(neo4j, repo, tenant),
            )
            evidence = (await retriever.retrieve(analysis)).evidence

            rows = await neo4j.find_facts_by_predicate(tenant, "maintenance_interval")
            facts = [_to_fact(r, tenant) for r in rows]
            assert len(facts) >= 2

            result = await CragPipeline().process(analysis, evidence, facts=facts)
            assert result.trace.conflicts >= 1
            assert result.decision.conflict_ids
            assert result.decision.action.value == "answer"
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
