"""Entity, fact and conflict contracts."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from dualis.contracts.common import EntityType, FactType, HandbookId


class Entity(BaseModel):
    """A canonical entity, optionally aligned across handbooks."""

    model_config = ConfigDict(extra="forbid")

    entity_id: str
    tenant_id: str
    canonical_id: str
    type: EntityType
    name: str
    normalized_name: str
    aliases: list[str] = Field(default_factory=list)
    description: str = ""
    confidence: float = Field(ge=0.0, le=1.0)
    review_status: str = "auto"
    active: bool = True


class Fact(BaseModel):
    """A structured, provenance-bearing fact extracted from a chunk."""

    model_config = ConfigDict(extra="forbid")

    fact_id: str
    tenant_id: str
    handbook_id: HandbookId
    fact_type: FactType
    subject_id: str
    predicate: str
    value_text: str
    value_number: float | None = None
    unit: str | None = None
    unit_normalized: str | None = None
    value_normalized: float | None = None
    conditions: str = ""
    confidence: float = Field(ge=0.0, le=1.0)
    extractor_version: str
    source_chunk_id: str
    active: bool = True


class Conflict(BaseModel):
    """A detected cross-handbook conflict between two facts."""

    model_config = ConfigDict(extra="forbid")

    conflict_id: str
    tenant_id: str
    type: str
    severity: str
    status: str = "open"
    summary: str
    resolution: str = ""
    requires_human: bool = False
    left_fact_id: str
    right_fact_id: str
