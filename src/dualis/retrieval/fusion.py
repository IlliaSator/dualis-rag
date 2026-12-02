"""Reciprocal Rank Fusion with per-source quotas (§12.3)."""

from __future__ import annotations

from dualis.contracts.evidence import Evidence

DEFAULT_K = 60


def reciprocal_rank_fusion(
    rankings: list[list[Evidence]],
    k: int = DEFAULT_K,
    weights: list[float] | None = None,
) -> list[Evidence]:
    """Fuse ranked lists into one ranking using RRF.

    Each source contributes ``1 / (k + rank)`` (rank starting at 1). The best
    evidence object per id is kept; its score is replaced by the fused score.
    """
    if not rankings:
        return []
    if weights is None:
        weights = [1.0] * len(rankings)
    scores: dict[str, float] = {}
    best: dict[str, Evidence] = {}
    for ranking, weight in zip(rankings, weights, strict=True):
        for index, evidence in enumerate(ranking):
            contribution = weight / (k + index + 1)
            scores[evidence.evidence_id] = scores.get(evidence.evidence_id, 0.0) + contribution
            best.setdefault(evidence.evidence_id, evidence)
    fused = [best[eid].model_copy(update={"score": score}) for eid, score in scores.items()]
    fused.sort(key=lambda e: e.score, reverse=True)
    return fused


def apply_source_quota(
    fused: list[Evidence], quota: int, per_source: dict[str, int] | None = None
) -> list[Evidence]:
    """Cap how many results a single handbook may contribute (no collapse)."""
    counts: dict[str, int] = {}
    result: list[Evidence] = []
    for evidence in fused:
        limit = (per_source or {}).get(evidence.handbook_id, quota)
        if counts.get(evidence.handbook_id, 0) >= limit:
            continue
        counts[evidence.handbook_id] = counts.get(evidence.handbook_id, 0) + 1
        result.append(evidence)
    return result
