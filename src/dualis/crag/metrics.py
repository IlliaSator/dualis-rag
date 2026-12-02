"""CRAG metrics: precision, over-refinement, abstention (§14.9)."""

from __future__ import annotations

from dataclasses import dataclass

from dualis.contracts.crag import CragAction


@dataclass
class CragMetrics:
    total: int = 0
    precision: float = 0.0
    over_refinement: float = 0.0
    abstention: float = 0.0


def compute_metrics(
    results: list[tuple[CragAction, CragAction, bool]],
) -> CragMetrics:
    """Compute CRAG metrics from (expected, predicted, was_sufficient) tuples.

    - precision: correct answers / answered cases
    - over_refinement: refined cases that were already sufficient / total
    - abstention: correct abstentions / cases that should abstain
    """
    total = len(results)
    answered = 0
    correct_answered = 0
    over = 0
    expected_abstain = 0
    correct_abstain = 0
    for expected, predicted, was_sufficient in results:
        if expected is CragAction.answer:
            answered += 1
            correct_answered += int(predicted is CragAction.answer)
        if expected is CragAction.abstain:
            expected_abstain += 1
            correct_abstain += int(predicted is CragAction.abstain)
        if predicted is CragAction.refine and was_sufficient:
            over += 1
    return CragMetrics(
        total=total,
        precision=correct_answered / answered if answered else 0.0,
        over_refinement=over / total if total else 0.0,
        abstention=correct_abstain / expected_abstain if expected_abstain else 0.0,
    )
