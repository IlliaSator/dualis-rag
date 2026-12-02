"""Retrieval metrics: Recall@k and nDCG@k (§21.7)."""

from __future__ import annotations

import math


def _dedupe(ids: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for doc_id in ids:
        if doc_id not in seen:
            seen.add(doc_id)
            result.append(doc_id)
    return result


def recall_at_k(retrieved: list[str], gold: set[str], k: int) -> float:
    """1.0 if any gold id appears in the top-k, else 0.0."""
    if not gold:
        return 0.0
    return 1.0 if gold & set(_dedupe(retrieved)[:k]) else 0.0


def ndcg_at_k(retrieved: list[str], gold: set[str], k: int) -> float:
    """Binary-relevance nDCG@k over gold ids (duplicates removed)."""
    if not gold:
        return 0.0
    unique = _dedupe(retrieved)
    dcg = sum(
        1.0 / math.log2(index + 2) for index, doc_id in enumerate(unique[:k]) if doc_id in gold
    )
    ideal_hits = min(len(gold), k)
    idcg = sum(1.0 / math.log2(index + 2) for index in range(ideal_hits))
    return dcg / idcg if idcg > 0 else 0.0


def mrr(retrieved: list[str], gold: set[str]) -> float:
    """Mean reciprocal rank of the first gold id."""
    if not gold:
        return 0.0
    for index, doc_id in enumerate(_dedupe(retrieved)):
        if doc_id in gold:
            return 1.0 / (index + 1)
    return 0.0


def precision_at_k(retrieved: list[str], gold: set[str], k: int) -> float:
    """Fraction of the top-k that is gold (0 if empty)."""
    unique = _dedupe(retrieved)[:k]
    if not unique or not gold:
        return 0.0
    return len(set(unique) & gold) / k
