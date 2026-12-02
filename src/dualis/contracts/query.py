"""Query analysis and retrieval planning contracts (§12.2)."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Intent = Literal[
    "fact_lookup",
    "parameter_lookup",
    "procedure",
    "troubleshooting",
    "comparison",
    "cross_handbook",
    "conflict_check",
    "meta",
    "out_of_scope",
]
Complexity = Literal["simple", "moderate", "complex"]
Language = Literal["en", "ru", "other"]
ResponseLanguage = Literal["en", "ru"]


class EntityMention(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    canonical_id: str | None = None
    type: str | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class QueryConstraints(BaseModel):
    model_config = ConfigDict(extra="forbid")

    equipment_ids: list[str] = Field(default_factory=list)
    doc_types: list[str] = Field(default_factory=list)
    language: Language | None = None
    as_of: date | None = None
    site: str | None = None
    roles: list[str] = Field(default_factory=list)


class SubQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    text: str
    source_hint: list[str] = Field(default_factory=list)


class QueryAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_query: str
    normalized_query: str
    language: Language
    response_language: ResponseLanguage
    intent: Intent
    complexity: Complexity
    source_hint: list[str]
    entities: list[EntityMention] = Field(default_factory=list)
    constraints: QueryConstraints = Field(default_factory=QueryConstraints)
    subquestions: list[SubQuestion] = Field(default_factory=list)
    needs_graph: bool = False
    needs_conflict_check: bool = False
    reason_short: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class RetrievalPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sources: list[str]
    subquestions: list[SubQuestion] = Field(default_factory=list)
    filters: QueryConstraints = Field(default_factory=QueryConstraints)
    use_graph: bool = False
    use_facts: bool = False
    top_k_per_source: int = 40
