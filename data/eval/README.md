# Evaluation dataset

- `questions.jsonl` — 30 English-first questions with `gold_doc_ids`.
- `gold_evidence.jsonl` — per-question gold document ids (chunk-level gold is
  derived from the active index snapshot at eval time).

Run:

```bash
dualis eval --dataset data/eval/questions.jsonl --out docs/evaluation/report.json
```

Metrics: Recall@20, Recall@5 and nDCG@10 (binary relevance). The Phase 2 gate is
Recall@20 ≥ 0.80 on this mini set; the corpus is intentionally tiny, so nDCG@10 is
the more discriminative signal. The full 150-question set lands in Phase 7.