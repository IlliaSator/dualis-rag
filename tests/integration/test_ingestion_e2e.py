"""End-to-end ingestion integration test (Phase 1 exit criteria).

Requires Postgres + Qdrant + Neo4j. Skipped automatically when any is unreachable.
Verifies: idempotent dual ingest (no duplicates), cross-handbook graph bridge,
rollback, and an error-free ingestion report.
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
from dualis.ingestion.manifest import load_manifest
from dualis.ingestion.pipeline import IngestionPipeline
from dualis.llm.embeddings import HashingEmbedder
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
            q = AsyncQdrantClient(url=s.qdrant_url)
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


async def test_dual_ingest_idempotent_bridge_and_rollback() -> None:
    s = get_settings()
    tenant = f"e2e-{uuid.uuid4().hex[:8]}"
    run_id = f"run-{uuid.uuid4().hex[:8]}"
    engine = create_async_engine(s.database_url)
    await create_schema(engine)
    sessionmaker = make_sessionmaker(engine)
    qdrant = QdrantAdapter(s.qdrant_url)
    neo4j = Neo4jAdapter(s.neo4j_uri, s.neo4j_user, s.neo4j_password)
    await neo4j.create_constraints()
    try:
        async with sessionmaker() as session:
            repo = PostgresRepository(session)
            await repo.ensure_tenant(tenant, tenant, tenant)
            pipeline = IngestionPipeline(repo, qdrant, neo4j, HashingEmbedder(), tenant)

            eq = load_manifest(DEMO / "manifest.equipment.yaml")
            ops = load_manifest(DEMO / "manifest.operations.yaml")

            r1 = await pipeline.ingest(eq, DEMO / "equipment", run_id=run_id)
            r2 = await pipeline.ingest(ops, DEMO / "operations", run_id=run_id)
            await session.commit()
            assert r1.status == "active" and not r1.errors
            assert r2.status == "active" and not r2.errors

            count_before = await repo.count_chunks(tenant)

            # Re-ingest equipment with the same run id -> no duplicates.
            await pipeline.ingest(eq, DEMO / "equipment", run_id=run_id)
            await session.commit()
            count_after = await repo.count_chunks(tenant)
            assert count_after == count_before

            # Cross-handbook bridge: pump-n204 (canonical n-204) in both handbooks.
            bridges = await neo4j.find_bridge(tenant, ["n-204"])
            assert len(bridges) == 1
            assert len(bridges[0]["per_handbook"]) == 2

            # Rollback deactivates the run's graph nodes.
            await pipeline.rollback("equipment", run_id)
            assert await neo4j.count_active_chunks(tenant) == 0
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
