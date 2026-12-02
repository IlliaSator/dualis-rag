"""Eval dataset loading."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EvalQuestion:
    id: str
    question: str
    gold_doc_ids: tuple[str, ...]


def load_questions(path: Path) -> list[EvalQuestion]:
    questions: list[EvalQuestion] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        data = json.loads(line)
        questions.append(
            EvalQuestion(
                id=data["id"],
                question=data["question"],
                gold_doc_ids=tuple(data["gold_doc_ids"]),
            )
        )
    return questions
