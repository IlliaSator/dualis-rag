"""Public Pydantic contracts for DUALIS RAG.

This package must not import infrastructure (storage, api, crew). It may only
depend on the standard library and Pydantic.
"""

from __future__ import annotations

from dualis.contracts.common import (
    Authority,
    ChunkType,
    DocumentLanguage,
    DocumentStatus,
    EntityType,
    FactType,
    HandbookId,
    IndexStatus,
    IngestionStatus,
    Locale,
)
from dualis.contracts.documents import (
    Chunk,
    DocumentBundle,
    DocumentMetadata,
    Section,
)
from dualis.contracts.errors import ProblemDetail
from dualis.contracts.facts import Conflict, Entity, Fact
from dualis.contracts.manifest import (
    HandbookManifest,
    ManifestDocument,
    ManifestSource,
)

__all__ = [
    "Authority",
    "Chunk",
    "ChunkType",
    "Conflict",
    "DocumentBundle",
    "DocumentLanguage",
    "DocumentMetadata",
    "DocumentStatus",
    "Entity",
    "EntityType",
    "Fact",
    "FactType",
    "HandbookId",
    "HandbookManifest",
    "IndexStatus",
    "IngestionStatus",
    "Locale",
    "ManifestDocument",
    "ManifestSource",
    "ProblemDetail",
    "Section",
]
