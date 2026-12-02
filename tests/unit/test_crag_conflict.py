"""Unit tests for conflict detection/resolution and the refinement loop."""

from __future__ import annotations

from dualis.contracts.common import FactType, HandbookId
from dualis.contracts.crag import (
    ConflictStatus,
    ConflictType,
    CragAction,
    CragDecision,
    ResolutionRule,
    SufficiencyGrade,
)
from dualis.contracts.evidence import Evidence
from dualis.contracts.facts import Fact
from dualis.contracts.query import EntityMention, QueryAnalysis, QueryConstraints
from dualis.crag.conflict import detect_conflicts, resolve_conflicts
from dualis.crag.refine import RefinementLoop


def _fact(
    fid: str,
    handbook: HandbookId,
    value: str,
    unit: str | None = None,
    number: float | None = None,
    conditions: str = "",
) -> Fact:
    return Fact(
        fact_id=fid,
        tenant_id="demo",
        handbook_id=handbook,
        fact_type=FactType.interval,
        subject_id="n-204",
        predicate="maintenance_interval",
        value_text=value,
        value_number=number,
        unit=unit,
        unit_normalized=unit,
        value_normalized=number,
        conditions=conditions,
        confidence=0.9,
        extractor_version="1.0.0",
        source_chunk_id="c1",
    )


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
        tokens=3,
    )


def _analysis() -> QueryAnalysis:
    return QueryAnalysis(
        original_query="interval N-204",
        normalized_query="interval n-204",
        language="en",
        response_language="en",
        intent="parameter_lookup",
        complexity="simple",
        source_hint=["equipment"],
        entities=[
            EntityMention(text="N-204", canonical_id="n-204", type="equipment", confidence=0.9)
        ],
        constraints=QueryConstraints(),
    )


def test_detect_interval_conflict() -> None:
    facts = [
        _fact("f1", HandbookId.equipment, "500 hours", "hours", 500.0),
        _fact("f2", HandbookId.operations, "250 hours", "hours", 250.0),
    ]
    conflicts = detect_conflicts(facts)
    assert len(conflicts) == 1
    assert conflicts[0].type is ConflictType.interval
    assert conflicts[0].severity == "high"


def test_no_conflict_when_equal() -> None:
    facts = [
        _fact("f1", HandbookId.equipment, "250 hours", "hours", 250.0),
        _fact("f2", HandbookId.operations, "250 hours", "hours", 250.0),
    ]
    assert detect_conflicts(facts) == []


def test_resolve_equipment_specific() -> None:
    facts = [
        _fact("f1", HandbookId.equipment, "500 hours", "hours", 500.0, conditions="duty: cooling"),
        _fact("f2", HandbookId.operations, "250 hours", "hours", 250.0),
    ]
    conflicts = resolve_conflicts(detect_conflicts(facts), facts)
    assert conflicts[0].resolution is ResolutionRule.equipment_specific
    assert conflicts[0].status is ConflictStatus.resolved
    assert not conflicts[0].requires_human


def test_resolve_manual_when_unresolved() -> None:
    facts = [
        _fact("f1", HandbookId.equipment, "500 hours", "hours", 500.0),
        _fact("f2", HandbookId.operations, "250 hours", "hours", 250.0),
    ]
    conflicts = resolve_conflicts(detect_conflicts(facts), facts)
    assert conflicts[0].resolution is ResolutionRule.manual
    assert conflicts[0].requires_human


async def test_refine_stops_on_sufficient() -> None:
    decision = CragDecision(
        action=CragAction.refine,
        grade=SufficiencyGrade.partial,
        reason="partial",
        target_sources=["operations"],
    )

    async def retrieve(analysis, sources, iteration):
        return [_ev("e2", "N-204 interval 500 hours")]

    state, evidence = await RefinementLoop().run(
        _analysis(), [_ev("e1", "N-204")], decision, retrieve
    )
    assert state.outcome is CragAction.answer
    assert state.iteration == 1
    assert len(evidence) == 2


async def test_refine_abstains_when_budget_exhausted() -> None:
    decision = CragDecision(
        action=CragAction.refine,
        grade=SufficiencyGrade.insufficient,
        reason="partial",
        target_sources=["operations"],
    )

    async def retrieve(analysis, sources, iteration):
        return [_ev(f"e{iteration}", "unrelated")]

    state, _ = await RefinementLoop(max_iterations=2).run(_analysis(), [], decision, retrieve)
    assert state.outcome is CragAction.abstain
    assert state.iteration == 2
