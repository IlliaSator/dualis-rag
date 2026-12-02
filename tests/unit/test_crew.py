"""Unit tests for the CrewAI deep investigator (fakes; no crewai needed)."""

from __future__ import annotations

from typing import Any

from dualis.contracts.evidence import Evidence, RetrievalTrace
from dualis.contracts.query import EntityMention, QueryAnalysis, QueryConstraints
from dualis.crew import CrewConfig, CrewReport, DeepInvestigator, Finding
from dualis.crew.tools import ReadonlyTools
from dualis.retrieval.context import build_context_pack
from dualis.retrieval.retriever import RetrievalResult


def _ev(eid: str = "e1") -> Evidence:
    return Evidence(
        evidence_id=eid,
        chunk_id=eid,
        doc_id="eq-m-017",
        doc_title="Pump",
        doc_version="3.2",
        handbook_id="equipment",
        section_path=["1"],
        text="N-204 500 degC",
        source="dense",
        tokens=3,
        content_hash="sha256:x",
        source_uri="demo://eq-m-017",
    )


class FakeRetriever:
    async def retrieve(self, analysis: Any) -> RetrievalResult:
        ev = [_ev()]
        return RetrievalResult(
            evidence=ev,
            context=build_context_pack(ev),
            trace=RetrievalTrace(query=analysis.normalized_query),
        )


class FakeNeo4j:
    async def find_facts(self, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        return []

    async def find_paths(self, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        return []


def _analysis() -> QueryAnalysis:
    return QueryAnalysis(
        original_query="interval N-204",
        normalized_query="interval n-204",
        language="en",
        response_language="en",
        intent="cross_handbook",
        complexity="complex",
        source_hint=["equipment", "operations"],
        entities=[
            EntityMention(text="N-204", canonical_id="n-204", type="equipment", confidence=0.9)
        ],
        constraints=QueryConstraints(),
    )


def _report(cost: float = 0.1, evidence_id: str = "e1") -> CrewReport:
    return CrewReport(
        summary="ok",
        findings=[Finding(claim="c", evidence_id=evidence_id, handbook_id="equipment")],
        evidence_ids=["e1"],
        cost_usd=cost,
    )


class FakeRunner:
    def __init__(
        self,
        report: CrewReport | None = None,
        error: bool = False,
        use_tools: bool = True,
        tool_calls: int = 1,
    ) -> None:
        self.report = report or _report()
        self.error = error
        self.use_tools = use_tools
        self.tool_calls = tool_calls

    async def run(self, analysis: QueryAnalysis, tools: ReadonlyTools) -> CrewReport:
        if self.error:
            raise RuntimeError("boom")
        if self.use_tools:
            for _ in range(self.tool_calls):
                await tools.search("q")
        return self.report


def _investigator(runner: FakeRunner, config: CrewConfig | None = None) -> DeepInvestigator:
    return DeepInvestigator(
        runner,
        FakeRetriever(),
        FakeNeo4j(),
        "demo",
        config=config,  # type: ignore[arg-type]
    )


async def test_deep_query_returns_validated_report() -> None:
    result = await _investigator(FakeRunner()).run(_analysis())
    assert not result.crew_fallback
    assert result.report is not None
    assert result.evidence_ids == ["e1"]


async def test_fallback_on_error() -> None:
    result = await _investigator(FakeRunner(error=True)).run(_analysis())
    assert result.crew_fallback
    assert "crew_error" in result.reason


async def test_fallback_on_invented_evidence() -> None:
    result = await _investigator(FakeRunner(report=_report(evidence_id="e2"))).run(_analysis())
    assert result.crew_fallback
    assert "invalid_report" in result.reason


async def test_fallback_over_budget() -> None:
    config = CrewConfig(max_cost_usd=0.05)
    result = await _investigator(FakeRunner(report=_report(cost=0.1)), config=config).run(
        _analysis()
    )
    assert result.crew_fallback
    assert result.reason == "over_budget"


async def test_fallback_on_tool_limit() -> None:
    config = CrewConfig(max_tool_results=3)
    result = await _investigator(FakeRunner(tool_calls=10), config=config).run(_analysis())
    assert result.crew_fallback
    assert "tool_limit" in result.reason
