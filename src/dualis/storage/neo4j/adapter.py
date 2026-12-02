"""Neo4j adapter: constraints, ingestion graph writes, activation, bridge queries.

All runtime queries are parameterized templates (allowlist); the LLM never
generates Cypher. Ingestion writes with ``active=false`` and activation flips
flags in a transaction.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from neo4j import AsyncGraphDatabase

from dualis.contracts.documents import Chunk, DocumentMetadata, Section
from dualis.contracts.facts import Entity, Fact

CONSTRAINTS: tuple[str, ...] = (
    "CREATE CONSTRAINT handbook_id IF NOT EXISTS FOR (h:Handbook) REQUIRE h.id IS UNIQUE",
    "CREATE CONSTRAINT document_id IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE",
    "CREATE CONSTRAINT section_id IF NOT EXISTS FOR (s:Section) REQUIRE s.id IS UNIQUE",
    "CREATE CONSTRAINT chunk_id IF NOT EXISTS FOR (c:Chunk) REQUIRE c.id IS UNIQUE",
    "CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE",
    "CREATE CONSTRAINT fact_id IF NOT EXISTS FOR (f:Fact) REQUIRE f.id IS UNIQUE",
    "CREATE CONSTRAINT conflict_id IF NOT EXISTS FOR (c:Conflict) REQUIRE c.id IS UNIQUE",
    "CREATE INDEX entity_lookup IF NOT EXISTS FOR (e:Entity) ON (e.tenant_id, e.canonical_id, e.active)",
    "CREATE INDEX entity_name IF NOT EXISTS FOR (e:Entity) ON (e.tenant_id, e.normalized_name)",
    "CREATE INDEX chunk_doc IF NOT EXISTS FOR (c:Chunk) ON (c.tenant_id, c.doc_id, c.active)",
    "CREATE INDEX fact_lookup IF NOT EXISTS FOR (f:Fact) ON (f.tenant_id, f.predicate, f.active)",
)

# Allowlist of relationship types used by bounded traversals.
ALLOWED_RELS: frozenset[str] = frozenset(
    {
        "CONTAINS",
        "HAS_SECTION",
        "HAS_CHUNK",
        "FROM_DOCUMENT",
        "MENTIONS",
        "SUBJECT",
        "OBJECT",
        "DERIVED_FROM",
        "CONFLICTS_WITH",
        "PART_OF",
        "HAS_COMPONENT",
        "HAS_FAILURE_CODE",
        "RESOLVED_BY",
        "GOVERNED_BY",
        "REQUIRES",
        "SAME_AS",
        "REFERENCES",
        "SUPERSEDES",
    }
)

BRIDGE_QUERY = """
MATCH (e:Entity {tenant_id: $tenant_id, active: true})<-[:MENTIONS]-(c:Chunk {active: true})
  -[:FROM_DOCUMENT]->(d:Document {active: true})
WHERE e.canonical_id IN $canonical_ids AND d.tenant_id = $tenant_id
WITH e, d.handbook_id AS handbook, collect(DISTINCT c)[..3] AS chunks
WITH e, collect({handbook: handbook, chunks: chunks}) AS per_handbook
WHERE size(per_handbook) = 2
RETURN e.canonical_id AS canonical_id, per_handbook
LIMIT $limit
"""


class Neo4jAdapter:
    def __init__(self, uri: str, user: str, password: str) -> None:
        self._driver = AsyncGraphDatabase.driver(uri, auth=(user, password))

    async def close(self) -> None:
        await self._driver.close()

    async def create_constraints(self) -> None:
        async with self._driver.session() as session:
            for statement in CONSTRAINTS:
                await session.run(statement)

    async def _run(self, query: str, **params: Any) -> None:
        async with self._driver.session() as session:
            await session.run(query, **params)

    async def write_graph(
        self,
        tenant_id: str,
        handbook_id: str,
        metadata: DocumentMetadata,
        sections: list[Section],
        chunks: list[Chunk],
        entities: list[Entity],
        facts: list[Fact],
        run_id: str,
    ) -> None:
        async with self._driver.session() as session:
            entity_by_canonical = {e.canonical_id: e.entity_id for e in entities}

            async def _tx(tx: object) -> None:
                await tx.run(  # type: ignore[attr-defined]
                    "MERGE (h:Handbook {id: $id}) SET h.tenant_id=$tenant_id, h.code=$code, "
                    "h.title=$title, h.authority=$authority",
                    id=f"{tenant_id}:{handbook_id}",
                    tenant_id=tenant_id,
                    code=handbook_id,
                    title=metadata.title,
                    authority=metadata.authority.value,
                )
                await tx.run(  # type: ignore[attr-defined]
                    "MERGE (d:Document {id: $id}) SET d.tenant_id=$tenant_id, d.handbook_id=$handbook_id, "
                    "d.doc_id=$doc_id, d.title=$title, d.doc_type=$doc_type, d.version=$version, "
                    "d.language=$language, d.authority=$authority, d.status=$status, d.active=false, "
                    "d.ingestion_run_id=$run_id, d.source_uri=$source_uri",
                    id=metadata.doc_id,
                    tenant_id=tenant_id,
                    handbook_id=handbook_id,
                    doc_id=metadata.doc_id,
                    title=metadata.title,
                    doc_type=metadata.doc_type,
                    version=metadata.version,
                    language=metadata.language.value,
                    authority=metadata.authority.value,
                    status="active",
                    run_id=run_id,
                    source_uri=metadata.source_uri,
                )
                for entity in entities:
                    await tx.run(  # type: ignore[attr-defined]
                        "MERGE (e:Entity {id: $id}) SET e.tenant_id=$tenant_id, "
                        "e.canonical_id=$canonical_id, e.type=$type, e.name=$name, "
                        "e.normalized_name=$normalized_name, e.aliases=$aliases, e.confidence=$confidence, "
                        "e.active=false, e.ingestion_run_id=$run_id",
                        id=entity.entity_id,
                        tenant_id=tenant_id,
                        canonical_id=entity.canonical_id,
                        type=entity.type.value,
                        name=entity.name,
                        normalized_name=entity.normalized_name,
                        aliases=entity.aliases,
                        confidence=entity.confidence,
                        run_id=run_id,
                    )
                for section in sections:
                    await tx.run(  # type: ignore[attr-defined]
                        "MERGE (s:Section {id: $id}) SET s.tenant_id=$tenant_id, s.doc_id=$doc_id, "
                        "s.title=$title, s.path=$path, s.ordinal=$ordinal, s.active=false",
                        id=section.section_id,
                        tenant_id=tenant_id,
                        doc_id=metadata.doc_id,
                        title=section.title,
                        path=section.path,
                        ordinal=section.ordinal,
                    )
                    await tx.run(  # type: ignore[attr-defined]
                        "MATCH (d:Document {id: $doc_id}) MATCH (s:Section {id: $sid}) "
                        "MERGE (d)-[:HAS_SECTION {ordinal: $ordinal}]->(s)",
                        doc_id=metadata.doc_id,
                        sid=section.section_id,
                        ordinal=section.ordinal,
                    )
                for chunk in chunks:
                    await tx.run(  # type: ignore[attr-defined]
                        "MERGE (c:Chunk {id: $id}) SET c.tenant_id=$tenant_id, c.doc_id=$doc_id, "
                        "c.section_id=$section_id, c.ordinal=$ordinal, c.text_hash=$text_hash, "
                        "c.chunk_type=$chunk_type, c.active=false, c.ingestion_run_id=$run_id",
                        id=chunk.chunk_id,
                        tenant_id=tenant_id,
                        doc_id=metadata.doc_id,
                        section_id=chunk.section_id,
                        ordinal=chunk.chunk_index,
                        text_hash=chunk.content_hash,
                        chunk_type=chunk.chunk_type.value,
                        run_id=run_id,
                    )
                    await tx.run(  # type: ignore[attr-defined]
                        "MATCH (s:Section {id: $sid}) MATCH (c:Chunk {id: $cid}) "
                        "MERGE (s)-[:HAS_CHUNK {ordinal: $ordinal}]->(c)",
                        sid=chunk.section_id,
                        cid=chunk.chunk_id,
                        ordinal=chunk.chunk_index,
                    )
                    await tx.run(  # type: ignore[attr-defined]
                        "MATCH (c:Chunk {id: $cid}) MATCH (d:Document {id: $doc_id}) "
                        "MERGE (c)-[:FROM_DOCUMENT]->(d)",
                        cid=chunk.chunk_id,
                        doc_id=metadata.doc_id,
                    )
                    for canonical in chunk.entities:
                        eid = entity_by_canonical.get(canonical)
                        if eid is None:
                            continue
                        await tx.run(  # type: ignore[attr-defined]
                            "MATCH (c:Chunk {id: $cid}) MATCH (e:Entity {id: $eid}) "
                            "MERGE (c)-[:MENTIONS {confidence: 1.0, active: false}]->(e)",
                            cid=chunk.chunk_id,
                            eid=eid,
                        )
                for fact in facts:
                    await tx.run(  # type: ignore[attr-defined]
                        "MERGE (f:Fact {id: $id}) SET f.tenant_id=$tenant_id, f.handbook_id=$handbook_id, "
                        "f.fact_type=$fact_type, f.predicate=$predicate, f.value_text=$value_text, "
                        "f.value_number=$value_number, f.unit=$unit, f.unit_normalized=$unit_normalized, "
                        "f.value_normalized=$value_normalized, f.conditions=$conditions, "
                        "f.confidence=$confidence, f.active=false, f.ingestion_run_id=$run_id, "
                        "f.source_chunk_id=$source_chunk_id, f.subject_id=$subject_id",
                        id=fact.fact_id,
                        tenant_id=tenant_id,
                        handbook_id=handbook_id,
                        fact_type=fact.fact_type.value,
                        predicate=fact.predicate,
                        value_text=fact.value_text,
                        value_number=fact.value_number,
                        unit=fact.unit,
                        unit_normalized=fact.unit_normalized,
                        value_normalized=fact.value_normalized,
                        conditions=fact.conditions,
                        confidence=fact.confidence,
                        run_id=run_id,
                        source_chunk_id=fact.source_chunk_id,
                        subject_id=fact.subject_id,
                    )
                    await tx.run(  # type: ignore[attr-defined]
                        "MATCH (f:Fact {id: $fid}) MATCH (c:Chunk {id: $cid}) "
                        "MERGE (f)-[:DERIVED_FROM]->(c)",
                        fid=fact.fact_id,
                        cid=fact.source_chunk_id,
                    )
                    await tx.run(  # type: ignore[attr-defined]
                        "MATCH (f:Fact {id: $fid}) MATCH (e:Entity {id: $eid}) "
                        "MERGE (f)-[:SUBJECT]->(e)",
                        fid=fact.fact_id,
                        eid=fact.subject_id,
                    )

            await session.execute_write(_tx)

    async def activate_run(
        self, tenant_id: str, run_id: str, handbook_id: str | None = None
    ) -> None:
        async with self._driver.session() as session:

            async def _tx(tx: object) -> None:
                if handbook_id is not None:
                    await tx.run(  # type: ignore[attr-defined]
                        "MATCH (n) WHERE n.tenant_id=$tenant_id AND n.handbook_id=$handbook_id "
                        "AND n.ingestion_run_id IS NOT NULL AND n.ingestion_run_id <> $run_id "
                        "AND n.active=true SET n.active=false",
                        tenant_id=tenant_id,
                        handbook_id=handbook_id,
                        run_id=run_id,
                    )
                    await tx.run(  # type: ignore[attr-defined]
                        "MATCH (c:Chunk {tenant_id: $tenant_id, active: true})"
                        "-[:FROM_DOCUMENT]->(d:Document {tenant_id: $tenant_id, handbook_id: $handbook_id}) "
                        "WHERE c.ingestion_run_id <> $run_id SET c.active=false",
                        tenant_id=tenant_id,
                        handbook_id=handbook_id,
                        run_id=run_id,
                    )
                else:
                    await tx.run(  # type: ignore[attr-defined]
                        "MATCH (n) WHERE n.tenant_id=$tenant_id AND n.ingestion_run_id IS NOT NULL "
                        "AND n.ingestion_run_id <> $run_id AND n.active=true SET n.active=false",
                        tenant_id=tenant_id,
                        run_id=run_id,
                    )
                await tx.run(  # type: ignore[attr-defined]
                    "MATCH (n) WHERE n.tenant_id=$tenant_id AND n.ingestion_run_id=$run_id SET n.active=true",
                    tenant_id=tenant_id,
                    run_id=run_id,
                )

            await session.execute_write(_tx)

    async def rollback_run(self, tenant_id: str, run_id: str) -> None:
        await self._run(
            "MATCH (n) WHERE n.tenant_id=$tenant_id AND n.ingestion_run_id=$run_id SET n.active=false",
            tenant_id=tenant_id,
            run_id=run_id,
        )

    async def count_active_chunks(self, tenant_id: str) -> int:
        async with self._driver.session() as session:
            result = await session.run(
                "MATCH (c:Chunk {tenant_id: $tenant_id, active: true}) RETURN count(c) AS n",
                tenant_id=tenant_id,
            )
            record = await result.single()
            return int(record["n"]) if record else 0

    async def find_bridge(
        self, tenant_id: str, canonical_ids: Iterable[str], limit: int = 10
    ) -> list[dict[str, object]]:
        async with self._driver.session() as session:
            result = await session.run(
                BRIDGE_QUERY,
                tenant_id=tenant_id,
                canonical_ids=list(canonical_ids),
                limit=limit,
            )
            return [dict(record) async for record in result]

    async def find_entities(
        self, tenant_id: str, canonical_ids: Iterable[str], limit: int = 50
    ) -> list[dict[str, Any]]:
        async with self._driver.session() as session:
            result = await session.run(
                "MATCH (e:Entity {tenant_id: $tenant_id, active: true}) "
                "WHERE e.canonical_id IN $ids "
                "RETURN e.id AS id, e.canonical_id AS canonical_id, e.type AS type, e.name AS name "
                "LIMIT $limit",
                tenant_id=tenant_id,
                ids=list(canonical_ids),
                limit=limit,
            )
            return [dict(record) async for record in result]

    async def find_facts(
        self,
        tenant_id: str,
        canonical_ids: Iterable[str],
        predicate: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        async with self._driver.session() as session:
            result = await session.run(
                "MATCH (e:Entity {tenant_id: $tenant_id, active: true})"
                "<-[:SUBJECT]-(f:Fact {tenant_id: $tenant_id, active: true}) "
                "WHERE e.canonical_id IN $ids AND ($predicate IS NULL OR f.predicate = $predicate) "
                "RETURN f.id AS id, f.fact_type AS fact_type, f.predicate AS predicate, "
                "f.value_text AS value_text, f.value_number AS value_number, f.unit AS unit, "
                "f.source_chunk_id AS chunk_id, f.confidence AS confidence, f.handbook_id AS handbook_id "
                "LIMIT $limit",
                tenant_id=tenant_id,
                ids=list(canonical_ids),
                predicate=predicate,
                limit=limit,
            )
            return [dict(record) async for record in result]

    async def find_facts_by_predicate(
        self, tenant_id: str, predicate: str, limit: int = 50
    ) -> list[dict[str, Any]]:
        async with self._driver.session() as session:
            result = await session.run(
                "MATCH (f:Fact {tenant_id: $tenant_id, active: true, predicate: $predicate}) "
                "RETURN f.id AS id, f.fact_type AS fact_type, f.predicate AS predicate, "
                "f.value_text AS value_text, f.value_number AS value_number, f.unit AS unit, "
                "f.source_chunk_id AS chunk_id, f.confidence AS confidence, "
                "f.handbook_id AS handbook_id, f.subject_id AS subject_id "
                "LIMIT $limit",
                tenant_id=tenant_id,
                predicate=predicate,
                limit=limit,
            )
            return [dict(record) async for record in result]

    async def find_paths(
        self, tenant_id: str, equipment_id: str, limit: int = 5
    ) -> list[dict[str, Any]]:
        async with self._driver.session() as session:
            result = await session.run(
                "MATCH path = (eq:Entity {tenant_id: $tenant_id, canonical_id: $equipment_id, active: true})"
                "-[:HAS_FAILURE_CODE]->(fc:Entity {tenant_id: $tenant_id, active: true})"
                "-[:RESOLVED_BY]->(proc:Entity {tenant_id: $tenant_id, active: true})"
                "-[:REQUIRES|GOVERNED_BY*1..2]->(req:Entity {tenant_id: $tenant_id, active: true}) "
                "RETURN [n IN nodes(path) | n.canonical_id] AS nodes, "
                "[r IN relationships(path) | type(r)] AS rels "
                "LIMIT $limit",
                tenant_id=tenant_id,
                equipment_id=equipment_id,
                limit=limit,
            )
            return [dict(record) async for record in result]
