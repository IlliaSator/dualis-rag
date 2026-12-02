"""Unit tests for context pack assembly."""

from __future__ import annotations

from dualis.contracts.evidence import Evidence
from dualis.retrieval.context import build_context_pack


def _ev(eid: str, text: str) -> Evidence:
    return Evidence(
        evidence_id=eid,
        chunk_id=eid,
        doc_id="d",
        doc_title="t",
        doc_version="1",
        handbook_id="equipment",
        section_path=["1"],
        text=text,
        source="dense",
        tokens=len(text.split()),
    )


def test_budget_drops_overflow() -> None:
    evidence = [_ev(str(i), "word " * 10) for i in range(5)]
    pack = build_context_pack(evidence, budget=25)
    assert pack.token_count <= 25
    assert len(pack.items) < 5
    assert pack.dropped >= 1


def test_fits_all_when_under_budget() -> None:
    evidence = [_ev("1", "a b c"), _ev("2", "d e f")]
    pack = build_context_pack(evidence, budget=100)
    assert len(pack.items) == 2
    assert pack.dropped == 0
    assert pack.items[0].rank == 0
