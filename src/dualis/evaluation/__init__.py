"""Evaluation package: dataset, metrics, runner, report."""

from __future__ import annotations

from dualis.evaluation.metrics import ndcg_at_k, recall_at_k
from dualis.evaluation.runner import EvalRunner

__all__ = ["EvalRunner", "ndcg_at_k", "recall_at_k"]
