"""Unit tests for the CRAG decision table and sufficiency grader."""

from __future__ import annotations

from dualis.contracts.crag import (
    ConflictRecord,
    ConflictStatus,
    ConflictType,
    CragAction,
    ResolutionRule,
    SufficiencyGrade,
)
from dualis.contracts.evidence import Evidence
from dualis.contracts.query import EntityMention, QueryAnalysis, QueryConstraints
from dualis.crag.decision import decide
from dualis.crag.grader import SufficiencyGrader


def _analysis(intent: str = "fact_lookup", sources: list[str] | None = None) -> QueryAnalysis:
    return QueryAnalysis(
        original_query="q",
        normalized_query="q",
        language="en",
        response_language="en",
        intent=intent,  # type: ignore[arg-type]
        complexity="simple",
        source_hint=sources or ["equipment", "operations"],
        entities=[
            EntityMention(text="N-204", canonical_id="n-204", type="equipment", confidence=0.9)
        ],
        constraints=QueryConstraints(),
    )


def _ev(text: str) -> Evidence:
    return Evidence(
        evidence_id="e1",
        chunk_id="c1",
        doc_id="d",
        doc_title="t",
        doc_version="1",
        handbook_id="equipment",
        section_path=["1"],
        text=text,
        source="dense",
        tokens=3,
    )


def _conflict() -> ConflictRecord:
    return ConflictRecord(
        conflict_id="cf1",
        type=ConflictType.interval,
        severity="high",
        left_fact_id="f1",
        right_fact_id="f2",
        left_value="500 hours",
        right_value="250 hours",
        left_handbook="equipment",
        right_handbook="operations",
        predicate="maintenance_interval",
        status=ConflictStatus.open,
        resolution=ResolutionRule.no_conflict,
    )


def test_row1_out_of_scope_abstains() -> None:
    d = decide(_analysis("out_of_scope"), SufficiencyGrade.out_of_scope)
    assert d.action is CragAction.abstain


def test_row2_sufficient_answers() -> None:
    d = decide(_analysis(), SufficiencyGrade.sufficient)
    assert d.action is CragAction.answer
    assert d.conflict_ids == []


def test_row3_sufficient_with_conflict_answers_with_block() -> None:
    d = decide(_analysis(), SufficiencyGrade.sufficient, has_conflict=True, conflict_ids=["cf1"])
    assert d.action is CragAction.answer
    assert d.conflict_ids == ["cf1"]


def test_row4_partial_resolved_refines() -> None:
    d = decide(_analysis(sources=["equipment"]), SufficiencyGrade.partial, entities_resolved=True)
    assert d.action is CragAction.refine
    assert "operations" in d.target_sources


def test_row5_partial_unresolved_clarifies() -> None:
    d = decide(_analysis(), SufficiencyGrade.partial, entities_resolved=False)
    assert d.action is CragAction.clarify
    assert d.clarification_questions


def test_row6_insufficient_single_source_reframes() -> None:
    d = decide(_analysis(sources=["equipment"]), SufficiencyGrade.insufficient)
    assert d.action is CragAction.reframe


def test_row7_insufficient_both_sources_abstains() -> None:
    d = decide(_analysis(sources=["equipment", "operations"]), SufficiencyGrade.insufficient)
    assert d.action is CragAction.abstain


def test_grader_no_evidence_insufficient() -> None:
    result = SufficiencyGrader().grade(_analysis(), [])
    assert result.grade is SufficiencyGrade.insufficient
    assert result.missing_slots == ["*"]


def test_grader_conflict() -> None:
    result = SufficiencyGrader().grade(_analysis(), [_ev("n-204 500")], [_conflict()])
    assert result.grade is SufficiencyGrade.conflict
    assert result.conflict_ids == ["cf1"]


def test_grader_sufficient() -> None:
    analysis = _analysis("parameter_lookup", sources=["equipment"])
    result = SufficiencyGrader().grade(analysis, [_ev("N-204 max_temp 500 degC")])
    assert result.grade is SufficiencyGrade.sufficient
    assert result.missing_slots == []


def test_grader_partial_missing_number() -> None:
    analysis = _analysis("parameter_lookup", sources=["equipment"])
    result = SufficiencyGrader().grade(analysis, [_ev("N-204 is a pump")])
    assert result.grade is SufficiencyGrade.partial
    assert "numeric_value" in result.missing_slots
