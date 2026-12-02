"""Entity linking + fact evidence with provenance (§12.5).

Facts live in Neo4j with a ``source_chunk_id``; the chunk text (source of truth)
is fetched from Postgres so fact evidence carries a verifiable quote.
"""

from __future__ import annotations

from typing import Any

from dualis.contracts.evidence import Evidence
from dualis.contracts.query import QueryAnalysis
from dualis.storage.neo4j import Neo4jAdapter
from dualis.storage.postgres import PostgresRepository


class GraphLinker:
    def __init__(self, neo4j: Neo4jAdapter, repo: PostgresRepository, tenant_id: str) -> None:
        self.neo4j = neo4j
        self.repo = repo
        self.tenant_id = tenant_id

    async def collect(
        self, analysis: QueryAnalysis, predicate: str | None = None
    ) -> list[Evidence]:
        canonical_ids = [e.canonical_id for e in analysis.entities if e.canonical_id]
        if not canonical_ids:
            return []
        facts: list[dict[str, Any]] = await self.neo4j.find_facts(
            self.tenant_id, canonical_ids, predicate=predicate
        )
        chunk_ids = list({f["chunk_id"] for f in facts if f.get("chunk_id")})
        chunks = await self.repo.get_chunks_by_ids(self.tenant_id, chunk_ids)

        evidence: list[Evidence] = []
        seen: set[str] = set()
        for fact in facts:
            chunk_id = fact.get("chunk_id")
            chunk = chunks.get(chunk_id) if isinstance(chunk_id, str) else None
            if chunk is None or fact["id"] in seen:
                continue
            seen.add(fact["id"])
            text = chunk.text
            evidence.append(
                Evidence(
                    evidence_id=fact["id"],
                    chunk_id=chunk.id,
                    doc_id=chunk.document_id,
                    doc_title="",
                    doc_version="",
                    handbook_id=fact.get("handbook_id", ""),
                    section_path=[],
                    text=text,
                    score=float(fact.get("confidence", 0.0)),
                    source="fact",
                    content_hash=chunk.content_hash,
                    source_uri="",
                    language="en",
                    authority="primary",
                    tokens=max(1, len(text.split())),
                )
            )
        return evidence
