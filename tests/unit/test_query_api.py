"""Unit tests for the query API (POST /query and SSE stream)."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from dualis.api.app import create_app
from dualis.contracts.evidence import Evidence, RetrievalTrace
from dualis.crag import CragPipeline
from dualis.orchestrator.deps import OrchestratorDeps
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
    async def retrieve(self, analysis: Any) -> RetrievalResult:
        ev = [_ev("N-204 max_temp 500 degC")]
        return RetrievalResult(
            evidence=ev,
            context=build_context_pack(ev),
            trace=RetrievalTrace(query=analysis.normalized_query),
        )


def _client() -> TestClient:
    async def provider() -> OrchestratorDeps:
        return OrchestratorDeps(
            analyzer=QueryAnalyzer(),
            retriever=FakeRetriever(),  # type: ignore[arg-type]
            crag=CragPipeline(),
            tenant_id="demo",
        )

    return TestClient(create_app(deps_provider=provider))


def test_query_returns_answer_with_citations() -> None:
    resp = _client().post("/query", json={"query": "max temperature N-204"})
    assert resp.status_code == 200
    body = resp.json()
    assert "500 degC" in body["answer"]
    assert body["citations"]
    assert body["decision"]["action"] == "answer"


def test_query_out_of_scope_abstains() -> None:
    resp = _client().post("/query", json={"query": "write a poem"})
    assert resp.status_code == 200
    assert "enough verified information" in resp.json()["answer"]


def test_stream_returns_event_stream() -> None:
    resp = _client().get("/query/stream", params={"query": "max temperature N-204"})
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers["content-type"]
    assert "analyze" in resp.text
    assert "answer" in resp.text
