"""Unit tests for eval metrics and dataset loading."""

from __future__ import annotations

from pathlib import Path

from dualis.evaluation.dataset import load_questions
from dualis.evaluation.metrics import ndcg_at_k, recall_at_k

DATASET = Path(__file__).parent.parent.parent / "data" / "eval" / "questions.jsonl"


def test_recall_at_k() -> None:
    assert recall_at_k(["a", "b", "c"], {"c"}, 3) == 1.0
    assert recall_at_k(["a", "b", "c"], {"d"}, 3) == 0.0
    assert recall_at_k(["a", "b", "c"], {"c"}, 2) == 0.0


def test_ndcg_at_k() -> None:
    assert ndcg_at_k(["a", "b"], {"a"}, 2) == 1.0
    assert ndcg_at_k(["x", "a"], {"a"}, 2) < 1.0
    assert ndcg_at_k(["x"], {"a"}, 2) == 0.0


def test_dataset_loads_30_questions() -> None:
    questions = load_questions(DATASET)
    assert len(questions) == 30
    assert questions[0].id == "q01"
    assert "eq-m-017" in questions[0].gold_doc_ids
