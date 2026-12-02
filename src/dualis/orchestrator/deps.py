"""Orchestrator dependencies (injected for testability)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from dualis.contracts.common import Locale
from dualis.contracts.facts import Fact
from dualis.contracts.query import QueryAnalysis
from dualis.crag import CragPipeline
from dualis.llm.provider import ChatPort
from dualis.orchestrator.budget import Budget
from dualis.retrieval.analysis import QueryAnalyzer
from dualis.retrieval.retriever import RetrievalPipeline
from dualis.storage.postgres import PostgresRepository

FactsFn = Callable[[QueryAnalysis], Awaitable[list[Fact]]]


@dataclass
class OrchestratorDeps:
    analyzer: QueryAnalyzer
    retriever: RetrievalPipeline
    crag: CragPipeline
    tenant_id: str
    locale: Locale = Locale.en
    facts_fn: FactsFn | None = None
    repo: PostgresRepository | None = None
    chat: ChatPort | None = None
    budget: Budget = field(default_factory=lambda: Budget(max_tokens=8000, max_iterations=2))
