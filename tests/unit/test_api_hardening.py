"""Unit tests for API hardening: trace, feedback, admin guard, idempotency."""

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


class FakeRetriever:
    def __init__(self) -> None:
        self.calls = 0

    async def retrieve(self, analysis: Any) -> RetrievalResult:
        self.calls += 1
        ev = [
            Evidence(
                evidence_id="e1",
                chunk_id="c1",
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
        ]
        return RetrievalResult(
            evidence=ev,
            context=build_context_pack(ev),
            trace=RetrievalTrace(query=analysis.normalized_query),
        )


def _client() -> tuple[TestClient, FakeRetriever]:
    retriever = FakeRetriever()

    async def provider() -> OrchestratorDeps:
        return OrchestratorDeps(
            analyzer=QueryAnalyzer(),
            retriever=retriever,  # type: ignore[arg-type]
            crag=CragPipeline(),
            tenant_id="demo",
        )

    return TestClient(create_app(deps_provider=provider)), retriever


def test_trace_header_present() -> None:
    client, _ = _client()
    resp = client.get("/health/live")
    assert resp.status_code == 200
    assert resp.headers.get("X-Trace-Id")


def test_feedback_roundtrip() -> None:
    client, _ = _client()
    resp = client.post("/feedback", json={"query": "q", "answer": "a", "rating": 5})
    assert resp.status_code == 202
    assert client.get("/feedback").json()["count"] >= 1


def test_admin_requires_token() -> None:
    client, _ = _client()
    assert client.get("/admin/stats").status_code == 403


def test_idempotency_returns_cached_response() -> None:
    client, retriever = _client()
    headers = {"Idempotency-Key": "k1"}
    first = client.post("/query", json={"query": "max temperature N-204"}, headers=headers)
    second = client.post("/query", json={"query": "max temperature N-204"}, headers=headers)
    assert first.status_code == 200
    assert first.json() == second.json()
    assert retriever.calls == 1


def test_metrics_endpoint() -> None:
    client, _ = _client()
    client.post("/query", json={"query": "max temperature N-204"})
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "dualis_query_total" in resp.text
