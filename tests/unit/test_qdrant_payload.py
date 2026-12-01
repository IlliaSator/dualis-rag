"""Unit tests for the Qdrant payload mapping (no server needed)."""

from __future__ import annotations

from datetime import date

from dualis.contracts.common import (
    Authority,
    ChunkType,
    DocumentLanguage,
    DocumentStatus,
    HandbookId,
)
from dualis.contracts.documents import Chunk
from dualis.storage.qdrant import chunk_to_payload


def _chunk() -> Chunk:
    return Chunk(
        chunk_id="c1",
        tenant_id="demo",
        handbook_id=HandbookId.equipment,
        doc_id="eq-m-017",
        doc_title="Pump N-204 Manual",
        doc_type="manual",
        doc_version="3.2",
        section_id="s1",
        section_path=["4 Operation", "4.2 Vibration"],
        parent_id="s1",
        chunk_index=12,
        chunk_type=ChunkType.table,
        text="Parameter | Value | Condition",
        language=DocumentLanguage.en,
        authority=Authority.primary,
        effective_from=date(2025, 3, 1),
        status=DocumentStatus.active,
        acl_groups=["demo-users"],
        source_uri="demo://equipment/eq-m-017#t-4-2",
        content_hash="sha256:abc",
        ingestion_run_id="run1",
        extractor_version="1.0.0",
        token_count=12,
    )


def test_payload_has_provenance_fields() -> None:
    payload = chunk_to_payload(_chunk())
    assert payload["handbook_id"] == "equipment"
    assert payload["chunk_id"] == "c1"
    assert payload["section_path"] == ["4 Operation", "4.2 Vibration"]
    assert payload["effective_from"] == "2025-03-01"
    assert payload["effective_to"] is None
    assert payload["content_hash"] == "sha256:abc"
    assert payload["text"].startswith("Parameter")


def test_payload_effective_to_serialized() -> None:
    chunk = _chunk()
    chunk.effective_to = date(2026, 1, 1)
    payload = chunk_to_payload(chunk)
    assert payload["effective_to"] == "2026-01-01"
