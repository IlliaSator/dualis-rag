"""CRAG contracts: sufficiency grading, decisions, conflicts, refinement (§14)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class SufficiencyGrade(StrEnum):
    sufficient = "sufficient"
    partial = "partial"
    insufficient = "insufficient"
    conflict = "conflict"
    out_of_scope = "out_of_scope"


class CragAction(StrEnum):
    answer = "answer"
    refine = "refine"
    reframe = "reframe"
    clarify = "clarify"
    abstain = "abstain"


class ConflictType(StrEnum):
    unit = "unit"
    interval = "interval"
    threshold = "threshold"
    version = "version"


class ResolutionRule(StrEnum):
    newer_version = "newer_version"
    primary_authority = "primary_authority"
    equipment_specific = "equipment_specific"
    no_conflict = "no_conflict"
    manual = "manual"


class ConflictStatus(StrEnum):
    open = "open"
    resolved = "resolved"
    manual = "manual"


class GraderResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    grade: SufficiencyGrade
    confidence: float = Field(ge=0.0, le=1.0)
    reasons: list[str] = Field(default_factory=list)
    missing_slots: list[str] = Field(default_factory=list)
    conflict_ids: list[str] = Field(default_factory=list)


class ConflictRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conflict_id: str
    type: ConflictType
    severity: str
    left_fact_id: str
    right_fact_id: str
    left_value: str
    right_value: str
    left_handbook: str
    right_handbook: str
    predicate: str
    status: ConflictStatus = ConflictStatus.open
    resolution: ResolutionRule = ResolutionRule.no_conflict
    requires_human: bool = False


class CragDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: CragAction
    grade: SufficiencyGrade
    reason: str
    refine_budget: int = 0
    target_sources: list[str] = Field(default_factory=list)
    conflict_ids: list[str] = Field(default_factory=list)
    clarification_questions: list[str] = Field(default_factory=list)


class RefinementStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    iteration: int
    action: str
    sources: list[str] = Field(default_factory=list)
    tokens_used: int = 0
    grade_after: SufficiencyGrade | None = None


class RefinementState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    iteration: int = 0
    max_iterations: int = 2
    token_budget: int = 4000
    tokens_used: int = 0
    history: list[RefinementStep] = Field(default_factory=list)
    outcome: CragAction = CragAction.abstain


class CragTrace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    grade: SufficiencyGrade
    action: CragAction
    iterations: int = 0
    conflicts: int = 0
    abstained: bool = False
    clarified: bool = False
    tokens_used: int = 0
