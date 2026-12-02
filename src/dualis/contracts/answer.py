"""Final answer contract (§13.3)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from dualis.contracts.crag import CragDecision
from dualis.contracts.evidence import Citation


class FinalAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str
    citations: list[Citation] = Field(default_factory=list)
    decision: CragDecision
    locale: str = "en"
    degraded: bool = False
    trace: dict[str, object] = Field(default_factory=dict)
