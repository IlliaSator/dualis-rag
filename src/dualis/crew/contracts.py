"""CrewAI deep-investigation contracts (§16).

CrewAI is a nested investigator invoked only in ``deep`` mode. It is read-only,
tenant-scoped, size/time-limited, and must never write to the databases or call
the orchestrator (no recursion). Its output is a validated report whose evidence
ids must come from actual tool calls.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim: str
    evidence_id: str
    handbook_id: str


class CrewReport(BaseModel):
    """Validated output of a deep investigation."""

    model_config = ConfigDict(extra="forbid")

    summary: str
    findings: list[Finding] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    cost_usd: float = Field(default=0.0, ge=0.0)


class CrewConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_iter: int = 5
    max_rpm: int = 10
    timeout_seconds: int = 120
    max_cost_usd: float = 0.5
    max_tool_results: int = 20


class DeepResult(BaseModel):
    """Result of a deep investigation, including the fallback marker."""

    model_config = ConfigDict(extra="forbid")

    report: CrewReport | None = None
    crew_fallback: bool = False
    reason: str = ""
    cost_usd: float = 0.0
    evidence_ids: list[str] = Field(default_factory=list)
