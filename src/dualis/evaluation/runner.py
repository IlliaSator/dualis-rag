"""Eval runner + report (§21.7, §21.12)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from dualis.contracts.query import QueryAnalysis
from dualis.evaluation.dataset import EvalQuestion
from dualis.evaluation.metrics import mrr, ndcg_at_k, precision_at_k, recall_at_k
from dualis.retrieval.analysis import QueryAnalyzer
from dualis.retrieval.retriever import RetrievalPipeline


@dataclass
class EvalReport:
    total: int = 0
    recall_at_20: float = 0.0
    recall_at_5: float = 0.0
    precision_at_5: float = 0.0
    ndcg_at_10: float = 0.0
    mrr: float = 0.0
    degraded: int = 0
    per_question: list[dict[str, object]] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "total": self.total,
            "recall_at_20": round(self.recall_at_20, 4),
            "recall_at_5": round(self.recall_at_5, 4),
            "precision_at_5": round(self.precision_at_5, 4),
            "ndcg_at_10": round(self.ndcg_at_10, 4),
            "mrr": round(self.mrr, 4),
            "degraded": self.degraded,
            "per_question": self.per_question,
        }


class EvalRunner:
    def __init__(self, pipeline: RetrievalPipeline, analyzer: QueryAnalyzer) -> None:
        self.pipeline = pipeline
        self.analyzer = analyzer

    async def run(self, questions: list[EvalQuestion]) -> EvalReport:
        report = EvalReport(total=len(questions))
        recall20: list[float] = []
        recall5: list[float] = []
        prec5: list[float] = []
        ndcg10: list[float] = []
        mrrs: list[float] = []
        for question in questions:
            analysis: QueryAnalysis = self.analyzer.analyze(question.question)
            result = await self.pipeline.retrieve(analysis)
            doc_ids = [e.doc_id for e in result.evidence]
            gold = set(question.gold_doc_ids)
            r20 = recall_at_k(doc_ids, gold, 20)
            r5 = recall_at_k(doc_ids, gold, 5)
            p5 = precision_at_k(doc_ids, gold, 5)
            n10 = ndcg_at_k(doc_ids, gold, 10)
            mr = mrr(doc_ids, gold)
            recall20.append(r20)
            recall5.append(r5)
            prec5.append(p5)
            ndcg10.append(n10)
            mrrs.append(mr)
            if result.trace.degraded:
                report.degraded += 1
            report.per_question.append(
                {
                    "id": question.id,
                    "recall@20": r20,
                    "recall@5": r5,
                    "precision@5": round(p5, 4),
                    "ndcg@10": round(n10, 4),
                    "mrr": round(mr, 4),
                    "top_doc": doc_ids[0] if doc_ids else None,
                }
            )
        report.recall_at_20 = sum(recall20) / len(recall20) if recall20 else 0.0
        report.recall_at_5 = sum(recall5) / len(recall5) if recall5 else 0.0
        report.precision_at_5 = sum(prec5) / len(prec5) if prec5 else 0.0
        report.ndcg_at_10 = sum(ndcg10) / len(ndcg10) if ndcg10 else 0.0
        report.mrr = sum(mrrs) / len(mrrs) if mrrs else 0.0
        return report


def write_report(report: EvalReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
