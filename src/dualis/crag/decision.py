"""CRAG decision table (§14.2): grade -> corrective action.

The table is pure and deterministic so it can be tested row by row.
"""

from __future__ import annotations

from dualis.contracts.common import HandbookId
from dualis.contracts.crag import (
    CragAction,
    CragDecision,
    SufficiencyGrade,
)
from dualis.contracts.query import QueryAnalysis

MAX_REFINE_BUDGET = 2


def decide(
    analysis: QueryAnalysis,
    grade: SufficiencyGrade,
    *,
    has_conflict: bool = False,
    entities_resolved: bool = True,
    conflict_ids: list[str] | None = None,
    available_sources: list[str] | None = None,
) -> CragDecision:
    """Apply the 7-row decision table and return the corrective action."""
    sources = available_sources if available_sources is not None else analysis.source_hint
    conflict_ids = conflict_ids or []

    # Row 1: out of scope / meta -> abstain (meta handled upstream).
    if grade is SufficiencyGrade.out_of_scope:
        return CragDecision(
            action=CragAction.abstain,
            grade=grade,
            reason="out_of_scope",
        )

    # Rows 2-3: sufficient -> answer (with a conflict block if any).
    if grade is SufficiencyGrade.sufficient:
        return CragDecision(
            action=CragAction.answer,
            grade=grade,
            reason="sufficient_with_conflict" if has_conflict else "sufficient",
            conflict_ids=conflict_ids,
        )

    # Grade conflict is answered with an explicit conflict block.
    if grade is SufficiencyGrade.conflict or has_conflict:
        return CragDecision(
            action=CragAction.answer,
            grade=SufficiencyGrade.conflict,
            reason="conflict_block",
            conflict_ids=conflict_ids,
        )

    # Row 4: partial + entities resolved -> refine the missing sources.
    if grade is SufficiencyGrade.partial and entities_resolved:
        target = [s for s in ("equipment", "operations") if s not in sources] or sources
        return CragDecision(
            action=CragAction.refine,
            grade=grade,
            reason="partial_missing_sources",
            refine_budget=MAX_REFINE_BUDGET,
            target_sources=target,
        )

    # Row 5: partial + entities unresolved -> clarify.
    if grade is SufficiencyGrade.partial:
        return CragDecision(
            action=CragAction.clarify,
            grade=grade,
            reason="partial_unresolved_entities",
            clarification_questions=[
                "Which equipment or tag is this about?",
                "Which document or procedure should I use?",
            ],
        )

    # Row 6: insufficient + single source -> reframe.
    if grade is SufficiencyGrade.insufficient and len(sources) <= 1:
        return CragDecision(
            action=CragAction.reframe,
            grade=grade,
            reason="insufficient_single_source",
            refine_budget=MAX_REFINE_BUDGET,
            target_sources=["equipment", "operations"],
        )

    # Row 7: insufficient + both sources -> abstain.
    return CragDecision(
        action=CragAction.abstain,
        grade=SufficiencyGrade.insufficient,
        reason="insufficient_both_sources",
    )


def is_handbook(value: str) -> bool:
    return value in {HandbookId.equipment.value, HandbookId.operations.value}
