"""Unit tests for rule-based entity and fact extraction."""

from __future__ import annotations

from datetime import date

from dualis.contracts.common import (
    Authority,
    ChunkType,
    DocumentLanguage,
    EntityType,
    FactType,
    HandbookId,
)
from dualis.contracts.documents import Chunk, DocumentMetadata
from dualis.ingestion.extraction import extract_entities, extract_facts


def _meta() -> DocumentMetadata:
    return DocumentMetadata(
        doc_id="eq-m-017",
        handbook_id=HandbookId.equipment,
        title="Pump Manual",
        doc_type="manual",
        version="3.2",
        effective_from=date(2025, 3, 1),
        language=DocumentLanguage.en,
        authority=Authority.primary,
        owner="Engineering",
        acl_groups=["demo-users"],
        source_uri="demo://equipment/eq-m-017",
    )


def _chunk(text: str, chunk_type: ChunkType = ChunkType.text) -> Chunk:
    return Chunk(
        chunk_id="c1",
        tenant_id="demo",
        handbook_id=HandbookId.equipment,
        doc_id="eq-m-017",
        doc_title="Pump Manual",
        doc_type="manual",
        doc_version="3.2",
        section_id="s1",
        section_path=["4"],
        parent_id="s1",
        chunk_index=0,
        chunk_type=chunk_type,
        text=text,
        language=DocumentLanguage.en,
        authority=Authority.primary,
        effective_from=date(2025, 3, 1),
        status="active",
        acl_groups=["demo-users"],
        source_uri="demo://equipment/eq-m-017",
        content_hash="sha256:x",
        ingestion_run_id="run1",
        extractor_version="1.0.0",
        token_count=10,
    )


def test_entities_extracted() -> None:
    text = "Pump N-204 shows fault F-204. See procedure OPS-P-017 under OPS-R-012. Role: mechanic."
    entities = extract_entities("demo", text)
    types = {e.type for e in entities}
    assert EntityType.equipment in types
    assert EntityType.failure_code in types
    assert EntityType.procedure in types
    assert EntityType.regulation in types
    assert EntityType.role in types
    canonicals = {e.canonical_id for e in entities}
    assert "n-204" in canonicals
    assert "f-204" in canonicals


def test_facts_extracted_from_text() -> None:
    chunk = _chunk(
        "Inspect every 250 hours.\n1. Lock out the pump.\n2. Replace the seal.\nRole: technician."
    )
    facts = extract_facts(chunk, [])
    types = {f.fact_type for f in facts}
    assert FactType.interval in types
    assert FactType.procedure_step in types
    assert FactType.role_requirement in types
    interval = next(f for f in facts if f.fact_type is FactType.interval)
    assert interval.value_number == 250.0
    assert interval.unit == "hours"


def test_parameter_fact_from_table() -> None:
    table = "| Parameter | Value | Unit |\n| --- | --- | --- |\n| max_temp | 500 | degC |"
    chunk = _chunk(table, ChunkType.table)
    facts = extract_facts(chunk, [])
    params = [f for f in facts if f.fact_type is FactType.parameter]
    assert params
    assert params[0].predicate == "max_temp"
    assert params[0].value_number == 500.0
    assert params[0].unit == "degC"


def test_fact_ids_deterministic() -> None:
    chunk = _chunk("Fault F-204 detected.")
    first = extract_facts(chunk, [])
    second = extract_facts(chunk, [])
    assert [f.fact_id for f in first] == [f.fact_id for f in second]
