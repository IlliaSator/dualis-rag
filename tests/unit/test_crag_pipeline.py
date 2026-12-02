"""Unit tests for the CragPipeline and conflict fixtures."""

from __future__ import annotations

import json
from pathlib import Path

from dualis.contracts.common import FactType, HandbookId
from dualis.contracts.crag import (
    ConflictType,
    CragAction,
    SufficiencyGrade,
)
from dualis.contracts.facts import Fact
from dualis.contracts.query import EntityMention, QueryAnalysis, QueryConstraints
from dualis.crag import CragPipeline, compute_metrics, detect_conflicts

FIXTURES = Path(__file__).parent.parent.parent / "data" / "crag" / "conflicts.jsonl"


def _analysis(
    intent: str = "fact_lookup", sources: list[str] | None = None, entities: list[str] | None = None
) -> QueryAnalysis:
    return QueryAnalysis(
        original_query="q",
        normalized_query="q",
        language="en",
        response_language="en",
        intent=intent,  # type: ignore[arg-type]
        complexity="simple",
        source_hint=sources or ["equipment", "operations"],
        entities=[
            EntityMention(text=e, canonical_id=e, type="equipment", confidence=0.9)
            for e in (entities or [])
        ],
        constraints=QueryConstraints(),
    )


def _facts_from_fixture() -> list[Fact]:
    facts: list[Fact] = []
    for line in FIXTURES.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        for side in ("left", "right"):
            s = data[side]
            facts.append(
                Fact(
                    fact_id=s["fact_id"],
                    tenant_id="demo",
                    handbook_id=HandbookId(s["handbook"]),
                    fact_type=FactType.interval,
                    subject_id=data["subject_id"],
                    predicate=data["predicate"],
                    value_text=s["value"],
                    value_number=s["number"],
                    unit=s["unit"],
                    unit_normalized=s["unit"],
                    value_normalized=s["number"],
                    conditions=s["conditions"],
                    confidence=0.9,
                    extractor_version="1.0.0",
                    source_chunk_id="c1",
                )
            )
    return facts


def test_conflict_fixtures_cover_four_types() -> None:
    conflicts = detect_conflicts(_facts_from_fixture())
    types = {c.type for c in conflicts}
    assert types == {
        ConflictType.interval,
        ConflictType.unit,
        ConflictType.threshold,
        ConflictType.version,
    }


async def test_pipeline_answers_with_conflict_block() -> None:
    pipeline = CragPipeline()
    result = await pipeline.process(_analysis(entities=["n-204"]), [], facts=_facts_from_fixture())
    assert result.decision.action is CragAction.answer
    assert result.decision.conflict_ids
    assert result.trace.conflicts >= 1


async def test_pipeline_abstains_when_insufficient_both_sources() -> None:
    pipeline = CragPipeline()
    result = await pipeline.process(_analysis(sources=["equipment", "operations"]), [])
    assert result.decision.action is CragAction.abstain
    assert result.decision.grade is SufficiencyGrade.insufficient


async def test_pipeline_refine_without_retriever_abstains() -> None:
    pipeline = CragPipeline()
    analysis = _analysis(intent="parameter_lookup", sources=["equipment"], entities=["n-204"])
    result = await pipeline.process(analysis, [])
    assert result.decision.action is CragAction.abstain
    assert result.decision.reason == "refine_without_retriever"


async def test_abstention_rate_at_least_0_9() -> None:
    pipeline = CragPipeline()
    cases = []
    for _ in range(5):
        cases.append((_analysis(sources=["equipment", "operations"]), []))
    for _ in range(5):
        cases.append((_analysis(intent="out_of_scope"), []))
    results = []
    for analysis, evidence in cases:
        result = await pipeline.process(analysis, evidence)
        results.append((CragAction.abstain, result.decision.action, False))
    metrics = compute_metrics(results)
    assert metrics.abstention >= 0.9
