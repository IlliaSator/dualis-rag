"""Ingestion manifest contracts."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator

from dualis.contracts.common import Authority, DocumentLanguage, HandbookId

REQUIRED_MANIFEST_FIELDS = (
    "doc_id",
    "file",
    "title",
    "doc_type",
    "version",
    "language",
    "authority",
    "effective_from",
    "acl_groups",
)


class ManifestSource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str = "local"
    path: str


class ManifestDocument(BaseModel):
    """A single document entry in a handbook manifest."""

    model_config = ConfigDict(extra="forbid")

    doc_id: str
    file: str
    title: str
    doc_type: str
    version: str
    effective_from: date
    effective_to: date | None = None
    language: DocumentLanguage
    authority: Authority
    acl_groups: list[str]
    checksum: str | None = None


class HandbookManifest(BaseModel):
    """A full handbook manifest: handbook header + documents."""

    model_config = ConfigDict(extra="forbid")

    id: HandbookId
    title: str
    authority: Authority
    owner: str
    default_acl: list[str]
    language: DocumentLanguage
    profile: str
    source: ManifestSource
    documents: list[ManifestDocument] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _flatten_handbook(cls, data: object) -> object:
        # Accept the §11.2 nested form (``handbook:`` + ``documents:``) as well
        # as a flat mapping.
        if isinstance(data, dict) and isinstance(data.get("handbook"), dict):
            merged = dict(data["handbook"])
            merged["documents"] = data.get("documents", [])
            return merged
        return data

    @model_validator(mode="after")
    def _document_ids_unique(self) -> HandbookManifest:
        seen: set[str] = set()
        for doc in self.documents:
            if doc.doc_id in seen:
                raise ValueError(f"duplicate doc_id in manifest: {doc.doc_id}")
            seen.add(doc.doc_id)
        return self
