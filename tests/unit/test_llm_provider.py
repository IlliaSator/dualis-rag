"""Unit tests for the LLM provider, embedder and answer synthesis (mock transport)."""

from __future__ import annotations

from typing import Any

import httpx

from dualis.contracts.common import Locale
from dualis.contracts.crag import CragAction, CragDecision, SufficiencyGrade
from dualis.contracts.evidence import Evidence
from dualis.crag import CragPipeline
from dualis.llm.embeddings import BgeM3Embedder
from dualis.llm.provider import OpenAICompatClient
from dualis.orchestrator.deps import OrchestratorDeps
from dualis.orchestrator.graph import build_answer
from dualis.retrieval.analysis import QueryAnalyzer

EID = "11111111-1111-5111-8111-111111111111"
INVENTED = "99999999-9999-4999-8999-999999999999"


async def test_openai_client_returns_content() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        return httpx.Response(200, json={"choices": [{"message": {"content": f"hi [{EID}]"}}]})

    client = OpenAICompatClient("http://x/v1", "k", "m", transport=httpx.MockTransport(handler))
    out = await client.complete([{"role": "user", "content": "q"}])
    assert out == f"hi [{EID}]"


def test_bge_embedder_returns_vector() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/embeddings"
        return httpx.Response(200, json={"data": [{"embedding": [0.1] * 1024}]})

    embedder = BgeM3Embedder("http://x/v1", "bge-m3", transport=httpx.MockTransport(handler))
    vectors = embedder.embed(["hello"])
    assert len(vectors) == 1
    assert len(vectors[0]) == 1024


def _ev() -> Evidence:
    return Evidence(
        evidence_id=EID,
        chunk_id="c1",
        doc_id="d",
        doc_title="t",
        doc_version="1",
        handbook_id="equipment",
        section_path=["1"],
        text="N-204 500 degC",
        source="dense",
        tokens=3,
        content_hash="sha256:x",
        source_uri="demo://d",
    )


def _state() -> dict[str, Any]:
    return {
        "query": "max temperature N-204",
        "decision": CragDecision(
            action=CragAction.answer,
            grade=SufficiencyGrade.sufficient,
            reason="sufficient",
            conflict_ids=[],
        ),
        "evidence": [_ev()],
        "tokens_used": 0,
        "budget_tokens": 8000,
    }


def _deps(chat: Any) -> OrchestratorDeps:
    return OrchestratorDeps(
        analyzer=QueryAnalyzer(),
        retriever=None,  # type: ignore[arg-type]
        crag=CragPipeline(),
        tenant_id="demo",
        locale=Locale.en,
        chat=chat,
    )


class FakeChat:
    def __init__(self, reply: str) -> None:
        self.reply = reply

    async def complete(self, messages: list[dict[str, str]], **kw: Any) -> str:
        return self.reply


async def test_answer_uses_llm_when_markers_valid() -> None:
    text, citations = await build_answer(_state(), _deps(FakeChat(f"Draft [{EID}]")))
    assert text == f"Draft [{EID}]"
    assert citations


async def test_answer_falls_back_on_invented_marker() -> None:
    text, citations = await build_answer(_state(), _deps(FakeChat(f"Draft [{INVENTED}]")))
    assert "Draft" not in text
    assert "N-204 500 degC" in text
    assert citations
