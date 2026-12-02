"""Unit tests for query analysis, RRF fusion and rerank/MMR."""

from __future__ import annotations

from dualis.contracts.common import Locale
from dualis.contracts.evidence import Evidence
from dualis.llm.embeddings import HashingEmbedder
from dualis.retrieval.analysis import QueryAnalyzer
from dualis.retrieval.fusion import apply_source_quota, reciprocal_rank_fusion
from dualis.retrieval.rerank import MMRReranker


def _ev(eid: str, handbook: str, text: str, score: float = 0.0) -> Evidence:
    return Evidence(
        evidence_id=eid,
        chunk_id=eid,
        doc_id="d",
        doc_title="t",
        doc_version="1",
        handbook_id=handbook,
        section_path=["1"],
        text=text,
        score=score,
        source="dense",
        tokens=3,
    )


def test_parameter_query_routes_equipment() -> None:
    analysis = QueryAnalyzer().analyze("What is the maximum temperature for N-204?")
    assert analysis.intent == "parameter_lookup"
    assert analysis.source_hint == ["equipment"]
    assert analysis.complexity == "simple"


def test_cross_handbook_needs_graph() -> None:
    analysis = QueryAnalyzer().analyze("What permits are required to repair F-204?")
    assert analysis.intent == "cross_handbook"
    assert analysis.source_hint == ["equipment", "operations"]
    assert analysis.needs_graph is True


def test_out_of_scope() -> None:
    analysis = QueryAnalyzer().analyze("Write a poem about pumps")
    assert analysis.intent == "out_of_scope"
    assert analysis.source_hint == []


def test_russian_detected() -> None:
    analysis = QueryAnalyzer().analyze("Какова максимальная температура N-204?", locale=Locale.ru)
    assert analysis.language == "ru"
    assert analysis.response_language == "ru"


def test_rrf_orders_by_combined_rank() -> None:
    a = [_ev("1", "equipment", "a"), _ev("2", "equipment", "b")]
    b = [_ev("2", "equipment", "b"), _ev("3", "operations", "c")]
    fused = reciprocal_rank_fusion([a, b])
    ids = [e.evidence_id for e in fused]
    assert ids[0] == "2"
    assert set(ids) == {"1", "2", "3"}


def test_source_quota_prevents_collapse() -> None:
    fused = [_ev(str(i), "equipment", "x") for i in range(5)] + [_ev("e", "operations", "y")]
    capped = apply_source_quota(fused, quota=2)
    assert sum(1 for e in capped if e.handbook_id == "equipment") == 2
    assert any(e.handbook_id == "operations" for e in capped)


def test_lexical_rerank_prefers_overlap() -> None:
    query = "vibration inspection interval"
    evidence = [
        _ev("1", "operations", "unrelated text about permits"),
        _ev("2", "operations", "vibration inspection interval is 250 hours"),
    ]
    ranked = MMRReranker().rerank(query, evidence, top_n=2)
    assert ranked[0].evidence_id == "2"


def test_mmr_reduces_redundancy() -> None:
    embedder = HashingEmbedder()
    query = "pump temperature"
    evidence = [
        _ev("1", "equipment", "pump temperature high"),
        _ev("2", "equipment", "pump temperature high"),
        _ev("3", "operations", "permit required"),
    ]
    ranked = MMRReranker(embedder=embedder).rerank(query, evidence, top_n=3)
    assert len(ranked) == 3
    assert ranked[0].evidence_id in {"1", "2"}
