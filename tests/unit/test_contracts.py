"""Tests for ingestion contracts and deterministic IDs."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from dualis.contracts import (
    Chunk,
    ChunkType,
    DocumentLanguage,
    DocumentMetadata,
    HandbookId,
    HandbookManifest,
)
from dualis.ingestion import ids


def _metadata() -> DocumentMetadata:
    return DocumentMetadata(
        doc_id="eq-m-017",
        handbook_id=HandbookId.equipment,
        title="Pump N-204 Manual",
        doc_type="manual",
        version="3.2",
        effective_from=date(2025, 3, 1),
        language=DocumentLanguage.en,
        authority="primary",
        owner="Engineering",
        acl_groups=["demo-users"],
        source_uri="demo://equipment/eq-m-017",
    )


def test_metadata_roundtrip() -> None:
    meta = _metadata()
    assert meta.handbook_id is HandbookId.equipment
    assert meta.effective_to is None


def test_metadata_rejects_missing_field() -> None:
    payload = _metadata().model_dump()
    del payload["owner"]
    with pytest.raises(ValidationError):
        DocumentMetadata.model_validate(payload)


def test_chunk_requires_core_fields() -> None:
    chunk = Chunk(
        chunk_id="c1",
        tenant_id="demo",
        handbook_id=HandbookId.equipment,
        doc_id="eq-m-017",
        doc_title="Pump N-204 Manual",
        doc_type="manual",
        doc_version="3.2",
        section_id="s1",
        section_path=["4 Operation"],
        parent_id="s1",
        chunk_index=0,
        chunk_type=ChunkType.table,
        text="Parameter | Value",
        language=DocumentLanguage.en,
        authority="primary",
        effective_from=date(2025, 3, 1),
        status="active",
        acl_groups=["demo-users"],
        source_uri="demo://equipment/eq-m-017#t1",
        content_hash="sha256:abc",
        ingestion_run_id="run1",
        extractor_version="1.0.0",
        token_count=12,
    )
    assert chunk.chunk_type is ChunkType.table


def test_manifest_rejects_duplicate_doc_id() -> None:
    doc = {
        "doc_id": "eq-m-017",
        "file": "eq-m-017.md",
        "title": "Pump",
        "doc_type": "manual",
        "version": "3.2",
        "effective_from": "2025-03-01",
        "language": "en",
        "authority": "primary",
        "acl_groups": ["demo-users"],
    }
    payload = {
        "id": "equipment",
        "title": "Equipment",
        "authority": "primary",
        "owner": "Engineering",
        "default_acl": ["demo-users"],
        "language": "en",
        "profile": "equipment_profile",
        "source": {"type": "local", "path": "data/demo/equipment"},
        "documents": [doc, doc],
    }
    with pytest.raises(ValidationError):
        HandbookManifest.model_validate(payload)


def test_ids_are_deterministic() -> None:
    sid = ids.section_id("demo", "equipment", "eq-m-017", "3.2", "4 Operation")
    cid = ids.chunk_id(sid, 3, "sha256:abc")
    assert ids.chunk_id(sid, 3, "sha256:abc") == cid
    assert ids.chunk_id(sid, 4, "sha256:abc") != cid


def test_content_hash_is_stable_and_normalized() -> None:
    a = ids.content_hash("Hello   world\n")
    b = ids.content_hash("Hello world")
    assert a == b
    assert a.startswith("sha256:")
