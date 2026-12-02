"""Unit tests for the graph linker (in-memory fakes)."""

from __future__ import annotations

from dualis.contracts.query import EntityMention, QueryAnalysis, QueryConstraints
from dualis.graph.linker import GraphLinker
from dualis.storage.postgres.models import Chunk as ChunkRow


class FakeNeo4j:
    async def find_facts(self, tenant, ids, predicate=None, limit=50):
        return [
            {
                "id": "fact-1",
                "fact_type": "parameter",
                "predicate": "max_temp",
                "value_text": "500",
                "value_number": 500.0,
                "unit": "degC",
                "chunk_id": "c1",
                "confidence": 0.9,
                "handbook_id": "equipment",
            }
        ]


class FakeRepo:
    async def get_chunks_by_ids(self, tenant, ids):
        return {
            "c1": ChunkRow(
                id="c1",
                tenant_id=tenant,
                document_id="eq-m-017",
                section_id="s1",
                ordinal=0,
                chunk_type="table",
                text="max_temp | 500 | degC",
                content_hash="sha256:x",
                token_count=5,
                qdrant_point_id="c1",
                active=True,
                ingestion_run_id="run1",
            )
        }


def _analysis() -> QueryAnalysis:
    return QueryAnalysis(
        original_query="max temperature N-204",
        normalized_query="max temperature n-204",
        language="en",
        response_language="en",
        intent="parameter_lookup",
        complexity="simple",
        source_hint=["equipment"],
        entities=[
            EntityMention(text="N-204", canonical_id="n-204", type="equipment", confidence=0.9)
        ],
        constraints=QueryConstraints(),
    )


async def test_linker_builds_fact_evidence_with_quote() -> None:
    linker = GraphLinker(FakeNeo4j(), FakeRepo(), "demo")  # type: ignore[arg-type]
    evidence = await linker.collect(_analysis())
    assert len(evidence) == 1
    ev = evidence[0]
    assert ev.source == "fact"
    assert ev.evidence_id == "fact-1"
    assert ev.text == "max_temp | 500 | degC"
    assert ev.content_hash == "sha256:x"
    assert ev.handbook_id == "equipment"


async def test_linker_empty_without_entities() -> None:
    analysis = _analysis()
    analysis.entities = []
    linker = GraphLinker(FakeNeo4j(), FakeRepo(), "demo")  # type: ignore[arg-type]
    assert await linker.collect(analysis) == []
