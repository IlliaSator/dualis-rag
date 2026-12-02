"""Query orchestration state (§15.2)."""

from __future__ import annotations

from typing import TypedDict

from dualis.contracts.crag import ConflictRecord, CragDecision
from dualis.contracts.evidence import Citation, ContextPack, Evidence
from dualis.contracts.facts import Fact
from dualis.contracts.query import QueryAnalysis


class QueryState(TypedDict, total=False):
    query: str
    locale: str
    tenant_id: str
    analysis: QueryAnalysis
    evidence: list[Evidence]
    facts: list[Fact]
    conflicts: list[ConflictRecord]
    decision: CragDecision
    context: ContextPack
    answer: str
    citations: list[Citation]
    route: str
    tokens_used: int
    budget_tokens: int
    trace: dict[str, object]
    error: str
