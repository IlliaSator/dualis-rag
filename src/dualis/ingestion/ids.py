"""Deterministic identifiers and content hashing (§11.6).

All IDs are UUIDv5 so that re-ingesting the same content is a no-op. The
namespace is fixed for the lifetime of the project.
"""

from __future__ import annotations

import hashlib
import unicodedata
import uuid

NAMESPACE = uuid.UUID("6f0f0f6e-6a0b-4f7a-9c2d-1f3a5b7c9d11")


def normalize_text(text: str) -> str:
    """Unicode NFKC + whitespace collapse, preserving case and punctuation."""
    normalized = unicodedata.normalize("NFKC", text)
    return " ".join(normalized.split())


def content_hash(text: str) -> str:
    """sha256 of the normalized text, prefixed with ``sha256:``."""
    digest = hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def section_id(tenant: str, handbook: str, doc_id: str, version: str, section_path: str) -> str:
    return str(uuid.uuid5(NAMESPACE, f"{tenant}:{handbook}:{doc_id}:{version}:{section_path}"))


def chunk_id(section_id_: str, chunk_index: int, content_hash_: str) -> str:
    return str(uuid.uuid5(NAMESPACE, f"{section_id_}:{chunk_index}:{content_hash_}"))


def fact_id(
    chunk_id_: str, fact_type: str, subject_id: str, predicate: str, value_hash: str
) -> str:
    return str(
        uuid.uuid5(NAMESPACE, f"{chunk_id_}:{fact_type}:{subject_id}:{predicate}:{value_hash}")
    )


def entity_id(tenant: str, entity_type: str, canonical_id: str) -> str:
    return str(uuid.uuid5(NAMESPACE, f"{tenant}:{entity_type}:{canonical_id}"))


def new_run_id() -> str:
    return str(uuid.uuid4())
