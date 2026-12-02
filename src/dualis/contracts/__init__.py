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
from dualis.contracts.evidence import (
    Citation,
    ContextItem,
    ContextPack,
    Evidence,
    RetrievalTrace,
)
from dualis.contracts.facts import Conflict, Entity, Fact
from dualis.contracts.manifest import (
    HandbookManifest,
    ManifestDocument,
    ManifestSource,
)
from dualis.contracts.query import (
    Complexity,
    EntityMention,
    Intent,
    QueryAnalysis,
    QueryConstraints,
    RetrievalPlan,
    SubQuestion,
)

__all__ = [
    "Authority",
    "Chunk",
    "ChunkType",
    "Citation",
    "Complexity",
    "Conflict",
    "ContextItem",
    "ContextPack",
    "DocumentBundle",
    "DocumentLanguage",
    "DocumentMetadata",
    "DocumentStatus",
    "Entity",
    "EntityMention",
    "EntityType",
    "Evidence",
    "Fact",
    "FactType",
    "HandbookId",
    "HandbookManifest",
    "IndexStatus",
    "IngestionStatus",
    "Intent",
    "Locale",
    "ManifestDocument",
    "ManifestSource",
    "ProblemDetail",
    "QueryAnalysis",
    "QueryConstraints",
    "RetrievalPlan",
    "RetrievalTrace",
    "Section",
    "SubQuestion",
]
