"""Integration tests for the Neo4j adapter (requires a running Neo4j).

Skipped automatically when Neo4j is unreachable. Verifies the cross-handbook
graph bridge (Phase 1 exit criterion).
"""

from __future__ import annotations

import asyncio
import uuid

import pytest
from neo4j import AsyncGraphDatabase

from dualis.config.settings import get_settings
from dualis.contracts.common import (
    Authority,
    ChunkType,
    DocumentLanguage,
    DocumentStatus,
    EntityType,
    HandbookId,
)
from dualis.contracts.documents import Chunk, DocumentMetadata, Section
from dualis.contracts.facts import Entity
from dualis.storage.neo4j import Neo4jAdapter


def _neo4j_available() -> bool:
    async def _check() -> bool:
        s = get_settings()
        driver = AsyncGraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))
        try:
            await driver.verify_connectivity()
            return True
        except Exception:
            return False
        finally:
            await driver.close()

    return asyncio.run(_check())


pytestmark = pytest.mark.skipif(not _neo4j_available(), reason="Neo4j not reachable")


def _meta(doc_id: str, handbook: HandbookId) -> DocumentMetadata:
    return DocumentMetadata(
        doc_id=doc_id,
        handbook_id=handbook,
        title=f"{doc_id} title",
        doc_type="manual",
        version="1.0",
        effective_from=__import__("datetime").date(2025, 1, 1),
        language=DocumentLanguage.en,
        authority=Authority.primary,
        owner="Engineering",
        acl_groups=["demo-users"],
        source_uri=f"demo://{handbook.value}/{doc_id}",
    )


def _chunk(tenant: str, doc_id: str, handbook: HandbookId, idx: int, run_id: str) -> Chunk:
    return Chunk(
        chunk_id=f"{tenant}-{doc_id}-{idx}",
        tenant_id=tenant,
        handbook_id=handbook,
        doc_id=doc_id,
        doc_title=f"{doc_id} title",
        doc_type="manual",
        doc_version="1.0",
        section_id=f"{tenant}-{doc_id}-s",
        section_path=["1"],
        parent_id=f"{tenant}-{doc_id}-s",
        chunk_index=idx,
        chunk_type=ChunkType.text,
        text=f"text {idx}",
        language=DocumentLanguage.en,
        authority=Authority.primary,
        effective_from=__import__("datetime").date(2025, 1, 1),
        status=DocumentStatus.active,
        acl_groups=["demo-users"],
        source_uri=f"demo://{handbook.value}/{doc_id}",
        content_hash=f"sha256:{idx}",
        ingestion_run_id=run_id,
        extractor_version="1.0.0",
        token_count=3,
        entities=["pump-n204"],
    )


async def test_cross_handbook_bridge_and_rollback() -> None:
    s = get_settings()
    adapter = Neo4jAdapter(s.neo4j_uri, s.neo4j_user, s.neo4j_password)
    tenant = f"test-{uuid.uuid4().hex[:8]}"
    run_id = f"run-{uuid.uuid4().hex[:8]}"
    entity = Entity(
        entity_id=f"{tenant}-e1",
        tenant_id=tenant,
        canonical_id="pump-n204",
        type=EntityType.equipment,
        name="Pump N-204",
        normalized_name="pump n-204",
        confidence=1.0,
    )
    try:
        await adapter.create_constraints()
        for doc_id, handbook in (
            ("eq-m-017", HandbookId.equipment),
            ("ops-p-017", HandbookId.operations),
        ):
            meta = _meta(doc_id, handbook)
            section = Section(
                section_id=f"{tenant}-{doc_id}-s",
                doc_id=doc_id,
                title="1",
                path=["1"],
                ordinal=0,
                text="text",
            )
            chunk = _chunk(tenant, doc_id, handbook, 0, run_id)
            await adapter.write_graph(
                tenant, handbook.value, meta, [section], [chunk], [entity], [], run_id
            )
        await adapter.activate_run(tenant, run_id)
        assert await adapter.count_active_chunks(tenant) == 2
        bridges = await adapter.find_bridge(tenant, ["pump-n204"])
        assert len(bridges) == 1
        assert len(bridges[0]["per_handbook"]) == 2

        # Rollback deactivates the run's nodes.
        await adapter.rollback_run(tenant, run_id)
        assert await adapter.count_active_chunks(tenant) == 0
    finally:
        async with adapter._driver.session() as session:
            await session.run("MATCH (n) WHERE n.tenant_id=$t DETACH DELETE n", t=tenant)
        await adapter.close()
