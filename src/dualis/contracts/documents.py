"""Document, section and chunk contracts (ingestion source of truth)."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from dualis.contracts.common import (
    Authority,
    ChunkType,
    DocumentLanguage,
    DocumentStatus,
    HandbookId,
)


class DocumentMetadata(BaseModel):
    """Front-matter metadata required for every document."""

    model_config = ConfigDict(extra="forbid")

    doc_id: str
    handbook_id: HandbookId
    title: str
    doc_type: str
    version: str
    effective_from: date
    effective_to: date | None = None
    language: DocumentLanguage
    authority: Authority
    owner: str
    acl_groups: list[str]
    source_uri: str
    checksum: str | None = None


class Section(BaseModel):
    """A heading-delimited section of a document."""

    model_config = ConfigDict(extra="forbid")

    section_id: str
    doc_id: str
    title: str
    path: list[str]
    ordinal: int
    page_from: int | None = None
    page_to: int | None = None
    text: str


class Chunk(BaseModel):
    """A retrievable fragment with full provenance (Postgres source of truth)."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: str
    tenant_id: str
    handbook_id: HandbookId
    doc_id: str
    doc_title: str
    doc_type: str
    doc_version: str
    section_id: str
    section_path: list[str]
    parent_id: str
    chunk_index: int
    chunk_type: ChunkType
    text: str
    parent_text: str = ""
    page_from: int | None = None
    page_to: int | None = None
    table_id: str | None = None
    row_from: int | None = None
    row_to: int | None = None
    language: DocumentLanguage
    authority: Authority
    effective_from: date
    effective_to: date | None = None
    status: DocumentStatus
    acl_groups: list[str]
    source_uri: str
    content_hash: str
    ingestion_run_id: str
    extractor_version: str
    token_count: int = Field(ge=0)
    entities: list[str] = Field(default_factory=list)
    facts: list[str] = Field(default_factory=list)
    quality_flags: list[str] = Field(default_factory=list)


class DocumentBundle(BaseModel):
    """A parsed document ready for chunking and indexing."""

    metadata: DocumentMetadata
    sections: list[Section]
    chunks: list[Chunk] = Field(default_factory=list)
