"""Evidence, citation, context pack and retrieval trace contracts (§12, §13)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Source = Literal["dense", "sparse", "graph", "fact"]


class Evidence(BaseModel):
    """A retrieved fragment with provenance, ready for grading/citation."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    chunk_id: str
    doc_id: str
    doc_title: str
    doc_version: str
    handbook_id: str
    section_path: list[str]
    text: str
    parent_text: str = ""
    score: float = 0.0
    source: Source
    page_from: int | None = None
    page_to: int | None = None
    content_hash: str = ""
    source_uri: str = ""
    language: str = "en"
    authority: str = "primary"
    tokens: int = 0


class Citation(BaseModel):
    """A verifiable pointer from a claim to an evidence fragment."""

    model_config = ConfigDict(extra="forbid")

    citation_id: str
    evidence_id: str
    doc_id: str
    doc_version: str
    section_path: list[str]
    quote: str
    page: int | None = None
    source_uri: str = ""


class ContextItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence: Evidence
    rank: int
    selected: bool = True


class ContextPack(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[ContextItem] = Field(default_factory=list)
    token_count: int = 0
    budget: int = 8000
    dropped: int = 0
    degraded: bool = False


class RetrievalTrace(BaseModel):
    """Structured, token-free trace of the retrieval path (§20.3)."""

    model_config = ConfigDict(extra="forbid")

    query: str
    language: str = "en"
    intent: str = ""
    sources: list[str] = Field(default_factory=list)
    dense_counts: dict[str, int] = Field(default_factory=dict)
    sparse_counts: dict[str, int] = Field(default_factory=dict)
    graph_entities: list[str] = Field(default_factory=list)
    facts_used: int = 0
    fused: int = 0
    reranked: int = 0
    selected: int = 0
    token_count: int = 0
    degraded: bool = False
    index_snapshot: dict[str, str] = Field(default_factory=dict)
