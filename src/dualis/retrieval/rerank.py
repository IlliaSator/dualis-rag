"""Cross-encoder-style rerank + Maximal Marginal Relevance (§12.4).

The production cross-encoder (BAAI/bge-reranker-v2-m3) is wired in a later phase;
this module provides the rerank/MMR algorithm over an EmbeddingPort so it is fully
testable offline. A lexical overlap score is used when no embedder is supplied.
"""

from __future__ import annotations

import math
import re

from dualis.contracts.evidence import Evidence
from dualis.llm.embeddings import EmbeddingPort

TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _lexical(query: str, text: str) -> float:
    q = set(t.lower() for t in TOKEN_RE.findall(query))
    t = set(w.lower() for w in TOKEN_RE.findall(text))
    if not q or not t:
        return 0.0
    return len(q & t) / len(q)


class MMRReranker:
    def __init__(self, embedder: EmbeddingPort | None = None, mmr_lambda: float = 0.7) -> None:
        self.embedder = embedder
        self.mmr_lambda = mmr_lambda

    def _score(self, query: str, evidence: Evidence) -> float:
        if self.embedder is None:
            return _lexical(query, evidence.text)
        qv, ev = self.embedder.embed([query, evidence.text])
        return _cosine(qv, ev)

    def rerank(self, query: str, evidence: list[Evidence], top_n: int = 12) -> list[Evidence]:
        if not evidence:
            return []
        relevance = {e.evidence_id: self._score(query, e) for e in evidence}
        vectors: dict[str, list[float]] = {}
        if self.embedder is not None:
            for vector, ev in zip(
                self.embedder.embed([e.text for e in evidence]), evidence, strict=True
            ):
                vectors[ev.evidence_id] = vector

        selected: list[Evidence] = []
        remaining = list(evidence)
        while remaining and len(selected) < top_n:
            best: Evidence | None = None
            best_value = -math.inf
            for candidate in remaining:
                if not selected or not vectors:
                    value = relevance[candidate.evidence_id]
                else:
                    redundancy = max(
                        _cosine(vectors[candidate.evidence_id], vectors[s.evidence_id])
                        for s in selected
                    )
                    value = (
                        self.mmr_lambda * relevance[candidate.evidence_id]
                        - (1 - self.mmr_lambda) * redundancy
                    )
                if value > best_value:
                    best_value = value
                    best = candidate
            if best is None:
                break
            selected.append(best.model_copy(update={"score": relevance[best.evidence_id]}))
            remaining.remove(best)
        return selected
