"""Read-only, tenant-scoped tools for the CrewAI investigator (§16.3).

Tools never write to any database and never call the orchestrator. They record
the evidence ids they return so the report can be validated against real calls.
"""

from __future__ import annotations

from typing import Any

from dualis.contracts.query import QueryAnalysis
from dualis.crew.contracts import CrewConfig
from dualis.retrieval.analysis import QueryAnalyzer
from dualis.retrieval.retriever import RetrievalPipeline
from dualis.storage.neo4j import Neo4jAdapter


class ToolLimitExceededError(Exception):
    pass


class ReadonlyTools:
    def __init__(
        self,
        retriever: RetrievalPipeline,
        neo4j: Neo4jAdapter,
        tenant_id: str,
        config: CrewConfig,
        analyzer: QueryAnalyzer | None = None,
    ) -> None:
        self.retriever = retriever
        self.neo4j = neo4j
        self.tenant_id = tenant_id
        self.config = config
        self.analyzer = analyzer or QueryAnalyzer()
        self.used_evidence_ids: set[str] = set()
        self.calls = 0

    def _charge(self) -> None:
        self.calls += 1
        if self.calls > self.config.max_tool_results:
            raise ToolLimitExceededError("max_tool_results exceeded")

    async def search(self, query: str, sources: list[str] | None = None) -> list[dict[str, Any]]:
        self._charge()
        analysis: QueryAnalysis = self.analyzer.analyze(query)
        if sources:
            analysis = analysis.model_copy(update={"source_hint": sources})
        result = await self.retriever.retrieve(analysis)
        out: list[dict[str, Any]] = []
        for ev in result.evidence:
            self.used_evidence_ids.add(ev.evidence_id)
            out.append(
                {
                    "evidence_id": ev.evidence_id,
                    "handbook_id": ev.handbook_id,
                    "doc_id": ev.doc_id,
                    "section_path": ev.section_path,
                    "text": ev.text,
                }
            )
        return out

    async def get_fact(
        self, canonical_id: str, predicate: str | None = None
    ) -> list[dict[str, Any]]:
        self._charge()
        rows = await self.neo4j.find_facts(self.tenant_id, [canonical_id], predicate=predicate)
        return rows

    async def get_path(self, equipment_id: str) -> list[dict[str, Any]]:
        self._charge()
        return await self.neo4j.find_paths(self.tenant_id, equipment_id)
