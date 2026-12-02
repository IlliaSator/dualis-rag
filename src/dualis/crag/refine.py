"""Bounded refinement loop (§14.6).

Runs at most ``max_iterations`` corrective retrievals within a token budget, then
re-grades. Stops early on sufficiency; abstains if the budget is exhausted.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from dualis.contracts.crag import (
    CragAction,
    CragDecision,
    RefinementState,
    RefinementStep,
    SufficiencyGrade,
)
from dualis.contracts.evidence import Evidence
from dualis.contracts.query import QueryAnalysis
from dualis.crag.grader import SufficiencyGrader

RetrieveFn = Callable[[QueryAnalysis, list[str], int], Awaitable[list[Evidence]]]


def _merge(existing: list[Evidence], new: list[Evidence]) -> list[Evidence]:
    seen = {e.evidence_id for e in existing}
    return existing + [e for e in new if e.evidence_id not in seen]


class RefinementLoop:
    def __init__(
        self,
        grader: SufficiencyGrader | None = None,
        max_iterations: int = 2,
        token_budget: int = 4000,
    ) -> None:
        self.grader = grader or SufficiencyGrader()
        self.max_iterations = max_iterations
        self.token_budget = token_budget

    async def run(
        self,
        analysis: QueryAnalysis,
        evidence: list[Evidence],
        decision: CragDecision,
        retrieve_fn: RetrieveFn,
    ) -> tuple[RefinementState, list[Evidence]]:
        state = RefinementState(max_iterations=self.max_iterations, token_budget=self.token_budget)
        current = evidence

        if decision.action not in {CragAction.refine, CragAction.reframe}:
            state.outcome = decision.action
            return state, current

        target = decision.target_sources or analysis.source_hint
        for iteration in range(self.max_iterations):
            if state.tokens_used >= self.token_budget:
                break
            new_evidence = await retrieve_fn(analysis, target, iteration)
            current = _merge(current, new_evidence)
            tokens = sum(e.tokens for e in new_evidence)
            state.tokens_used += tokens
            grade = self.grader.grade(analysis, current).grade
            state.iteration = iteration + 1
            state.history.append(
                RefinementStep(
                    iteration=iteration + 1,
                    action=decision.action.value,
                    sources=target,
                    tokens_used=tokens,
                    grade_after=grade,
                )
            )
            if grade is SufficiencyGrade.sufficient:
                state.outcome = CragAction.answer
                return state, current

        final_grade = self.grader.grade(analysis, current).grade
        if final_grade in {SufficiencyGrade.sufficient, SufficiencyGrade.conflict}:
            state.outcome = CragAction.answer
        elif final_grade is SufficiencyGrade.partial:
            state.outcome = CragAction.clarify
        else:
            state.outcome = CragAction.abstain
        return state, current
