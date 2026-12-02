"""Background worker (ingestion/eval tasks). Phase 6 runs a one-shot reindex."""

from __future__ import annotations

from dualis.worker.main import main, reindex

__all__ = ["main", "reindex"]
