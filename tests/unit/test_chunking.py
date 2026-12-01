"""Golden tests for structure-aware chunking."""

from __future__ import annotations

from datetime import date

from dualis.contracts.common import (
    Authority,
    ChunkType,
    DocumentLanguage,
    HandbookId,
)
from dualis.contracts.documents import DocumentMetadata, Section
from dualis.ingestion.chunking import PROFILES, chunk_document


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


def _section(text: str, sid: str = "s1") -> Section:
    return Section(
        section_id=sid,
        doc_id="eq-m-017",
        title="4 Operation",
        path=["4 Operation"],
        ordinal=0,
        text=text,
    )


def test_table_is_not_split() -> None:
    table = "| Parameter | Value | Unit |\n| --- | --- | --- |\n| max_temp | 500 | degC |"
    chunks = chunk_document(_meta(), [_section(table)], "demo", "run1")
    assert len(chunks) == 1
    assert chunks[0].chunk_type is ChunkType.table
    assert "max_temp" in chunks[0].text


def test_ids_are_deterministic() -> None:
    text = " ".join(f"Sentence number {i} has some words." for i in range(60))
    first = chunk_document(_meta(), [_section(text)], "demo", "run1")
    second = chunk_document(_meta(), [_section(text)], "demo", "run1")
    assert [c.chunk_id for c in first] == [c.chunk_id for c in second]


def test_chunks_respect_token_ceiling_and_overlap() -> None:
    profile = PROFILES["equipment_profile"]
    text = " ".join(f"Sentence number {i} has some words." for i in range(120))
    chunks = chunk_document(_meta(), [_section(text)], "demo", "run1")
    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.token_count <= profile.target_max + 40
        assert chunk.text.strip()
    # Adjacent chunks share an overlapping sentence.
    first_sentences = set(chunks[0].text.split(". "))
    second_sentences = set(chunks[1].text.split(". "))
    assert first_sentences & second_sentences


def test_operations_profile_used() -> None:
    text = " ".join(f"Step {i}: do the thing carefully." for i in range(80))
    chunks = chunk_document(
        _meta(), [_section(text)], "demo", "run1", profile_name="operations_profile"
    )
    assert chunks
    assert all(c.token_count <= PROFILES["operations_profile"].target_max + 40 for c in chunks)
