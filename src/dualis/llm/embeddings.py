"""Embedding ports and adapters.

The production adapter (BAAI/bge-m3) is wired in Phase 2. ``HashingEmbedder`` is
a deterministic, dependency-free embedder used for tests and the offline demo; it
is a real, stable transform (not a stub) and is clearly labelled as such.
"""

from __future__ import annotations

import hashlib
from typing import Protocol, runtime_checkable

DEFAULT_DIMENSION = 1024


@runtime_checkable
class EmbeddingPort(Protocol):
    dimension: int

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class HashingEmbedder:
    """Deterministic bag-of-words hashing embedder (unit-normalized)."""

    def __init__(self, dimension: int = DEFAULT_DIMENSION) -> None:
        self.dimension = dimension

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        for token in text.lower().split():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign
        norm = sum(v * v for v in vector) ** 0.5
        if norm > 0:
            vector = [v / norm for v in vector]
        return vector

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]


def sparse_vector(text: str) -> tuple[list[int], list[float]]:
    """Derive a sparse vector from tokens (indices mod 10000)."""
    indices: list[int] = []
    values: list[float] = []
    seen: dict[int, float] = {}
    for token in text.lower().split():
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % 10000
        seen[index] = seen.get(index, 0.0) + 1.0
    for index, value in seen.items():
        indices.append(index)
        values.append(value)
    return indices, values
