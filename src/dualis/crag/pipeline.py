"""CragPipeline: grade -> decide -> (refine) -> trace (§14).

Decoupled from retrieval via a ``retrieve_fn`` callback so it is testable offline
and reusable by the API/worker.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from dualis.contracts.crag import (
    ConflictRecord,
    CragAction,
    CragDecision,
    CragTrace,
)
from dualis.contracts.evidence import Evidence
from dualis.contracts.facts import Fact
from dualis.contracts.query import QueryAnalysis
from dualis.crag.conflict import detect_conflicts, resolve_conflicts
from dualis.crag.decision import decide
from dualis.crag.grader import SufficiencyGrader
from dualis.crag.refine import RefinementLoop, RetrieveFn

EntitiesResolved = Callable[[QueryAnalysis, list[Evidence]], bool]


@dataclass
class CragResult:
    decision: CragDecision
    evidence: list[Evidence]
    trace: CragTrace
    conflicts: list[ConflictRecord]


def _default_entities_resolved(analysis: QueryAnalysis, evidence: list[Evidence]) -> bool:
    required = [e.canonical_id for e in analysis.entities if e.canonical_id]
    if not required:
        return True
    for slot in required:
        lowered = slot.lower()
        if not any(lowered in ev.text.lower() for ev in evidence):
            return False
    return True


class CragPipeline:
    def __init__(
        self,
        grader: SufficiencyGrader | None = None,
        refinement: RefinementLoop | None = None,
        entities_resolved: EntitiesResolved | None = None,
    ) -> None:
        self.grader = grader or SufficiencyGrader()
        self.refinement = refinement or RefinementLoop()
        self.entities_resolved = entities_resolved or _default_entities_resolved

    async def process(
        self,
        analysis: QueryAnalysis,
        evidence: list[Evidence],
        facts: list[Fact] | None = None,
        retrieve_fn: RetrieveFn | None = None,
    ) -> CragResult:
        conflicts: list[ConflictRecord] = []
        if facts:
            conflicts = resolve_conflicts(detect_conflicts(facts), facts)

        grader_result = self.grader.grade(analysis, evidence, conflicts)
        resolved = self.entities_resolved(analysis, evidence) if evidence else False
        decision = decide(
            analysis,
            grader_result.grade,
            has_conflict=bool(conflicts),
            entities_resolved=resolved,
            conflict_ids=[c.conflict_id for c in conflicts],
        )

        iterations = 0
        if decision.action in {CragAction.refine, CragAction.reframe}:
            if retrieve_fn is None:
                decision = CragDecision(
                    action=CragAction.abstain,
                    grade=grader_result.grade,
                    reason="refine_without_retriever",
                )
            else:
                state, evidence = await self.refinement.run(
                    analysis, evidence, decision, retrieve_fn
                )
                iterations = state.iteration
                decision = CragDecision(
                    action=state.outcome,
                    grade=self.grader.grade(analysis, evidence, conflicts).grade,
                    reason=decision.reason,
                    conflict_ids=decision.conflict_ids,
                )

        trace = CragTrace(
            grade=grader_result.grade,
            action=decision.action,
            iterations=iterations,
            conflicts=len(conflicts),
            abstained=decision.action is CragAction.abstain,
            clarified=decision.action is CragAction.clarify,
            tokens_used=sum(e.tokens for e in evidence),
        )
        return CragResult(decision=decision, evidence=evidence, trace=trace, conflicts=conflicts)
