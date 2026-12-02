"""Unit tests for the LangGraph orchestrator: path, resume, stream."""

from __future__ import annotations

from typing import Any

from dualis.contracts.common import Locale
from dualis.contracts.evidence import Evidence, RetrievalTrace
from dualis.crag import CragPipeline
from dualis.orchestrator.deps import OrchestratorDeps
from dualis.orchestrator.graph import build_graph, stream_query
from dualis.retrieval.analysis import QueryAnalyzer
from dualis.retrieval.context import build_context_pack
from dualis.retrieval.retriever import RetrievalResult


def _ev(text: str) -> Evidence:
    return Evidence(
        evidence_id="e1",
        chunk_id="c1",
        doc_id="eq-m-017",
        doc_title="Pump",
        doc_version="3.2",
        handbook_id="equipment",
        section_path=["4.1"],
        text=text,
        source="dense",
        tokens=4,
        content_hash="sha256:x",
        source_uri="demo://eq-m-017",
    )


class FakeRetriever:
    def __init__(self, evidence: list[Evidence]) -> None:
        self.evidence = evidence
        self.calls = 0

    async def retrieve(self, analysis: Any) -> RetrievalResult:
        self.calls += 1
        return RetrievalResult(
            evidence=self.evidence,
            context=build_context_pack(self.evidence),
            trace=RetrievalTrace(query=analysis.normalized_query, sources=analysis.source_hint),
        )


def _deps(evidence: list[Evidence]) -> tuple[OrchestratorDeps, FakeRetriever]:
    retriever = FakeRetriever(evidence)
    deps = OrchestratorDeps(
        analyzer=QueryAnalyzer(),
        retriever=retriever,  # type: ignore[arg-type]
        crag=CragPipeline(),
        tenant_id="demo",
        locale=Locale.en,
    )
    return deps, retriever


async def test_out_of_scope_skips_retrieval() -> None:
    deps, retriever = _deps([_ev("N-204 500 degC")])
    graph = build_graph(deps)
    state = await graph.ainvoke(
        {"query": "Write a poem about pumps"}, config={"configurable": {"thread_id": "t1"}}
    )
    assert retriever.calls == 0
    assert "enough verified information" in state["answer"]


async def test_sufficient_path_answers_with_citations() -> None:
    deps, retriever = _deps([_ev("N-204 max_temp 500 degC")])
    graph = build_graph(deps)
    state = await graph.ainvoke(
        {"query": "max temperature N-204"}, config={"configurable": {"thread_id": "t2"}}
    )
    assert retriever.calls == 1
    assert "500 degC" in state["answer"]
    assert state["citations"]


async def test_resume_with_checkpointer() -> None:
    deps, _ = _deps([_ev("N-204 max_temp 500 degC")])
    graph = build_graph(deps)
    config = {"configurable": {"thread_id": "t3"}}
    first = await graph.ainvoke({"query": "max temperature N-204"}, config=config)
    assert first["answer"]
    snapshot = await graph.aget_state(config)
    assert snapshot.values.get("answer")
    second = await graph.ainvoke({"query": "rated flow N-204"}, config=config)
    assert second["answer"]


async def test_stream_yields_node_updates() -> None:
    deps, _ = _deps([_ev("N-204 max_temp 500 degC")])
    graph = build_graph(deps)
    nodes = []
    async for event in stream_query(graph, {"query": "max temperature N-204"}, "t4"):
        nodes.append(event["node"])
    assert "analyze" in nodes
    assert "retrieve" in nodes
    assert "grade" in nodes
    assert "answer" in nodes
