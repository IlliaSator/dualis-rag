# DUALIS RAG — Final Report (v1.0.0)

## Summary

DUALIS RAG is a modular, citation-first, dual-source agentic RAG system. It
answers questions over two independent handbooks (`equipment`, `operations`),
grounds every claim in a verifiable source fragment, surfaces and resolves
cross-handbook conflicts by explicit precedence, and abstains when evidence is
insufficient.

## What was built (phases 0–8)

| Phase | Deliverable | Evidence |
|---|---|---|
| 0 Bootstrap | Repo, ADR-0001..0005, Compose, health, CI, dependency spike | clean `make up`, 7/7 health |
| 1 Ingestion | Parsers, chunking, Qdrant/Neo4j/Postgres, facts, CLI | idempotent dual ingest, graph bridge, rollback |
| 2 Retrieval | Query analysis, dense+sparse+RRF, MMR, graph/fact, eval | Recall@20=0.900, p95=209ms |
| 3 CRAG | Grader, 7-row decision table, conflicts, refinement, abstention | abstention=1.0, live 500h/250h conflict |
| 4 Orchestrator | LangGraph state machine, checkpointer, SSE, /query | path/resume/stream tests |
| 5 CrewAI | Nested read-only investigator, validation, fallback | deep query + fallback tests |
| 6 API/UI | Hardened API, Next.js chat, i18n, a11y, worker | web build, API tests |
| 7 Hardening | 150-eval, /metrics, load, security, runbooks, backup | Recall@20=0.827, p95=101ms, bandit clean |
| 8 Release | GHCR release, Pages docs, badges, v1.0.0 | mkdocs strict build |

## Key metrics

- Retrieval Recall@20: **0.900** (30-Q) / **0.827** (150-Q); nDCG@10 0.647; MRR 0.648.
- Query p95 latency: **101–209 ms** (≤ 3 s target).
- CRAG abstention: **1.0** (≥ 0.9 target).
- Security: bandit **0 high**; pip-audit informational.
- Health: `make doctor` **7/7**.

## Architecture

LangGraph orchestrates; CrewAI investigates deeply (read-only, fallback-safe);
CRAG grades sufficiency and applies corrective actions; Qdrant (dense+sparse) and
Neo4j (graph/facts/conflicts) are derived indices over Postgres (source of truth).
The API is FastAPI (async, SSE); the UI is Next.js (English default, Russian on demand).

## Known limitations

- Embeddings/reranker use a deterministic offline hashing embedder; production
  wires `BAAI/bge-m3` + `bge-reranker-v2-m3` (Phase 2+ hardening).
- Real CrewAIRunner is gated behind the `stack` extra (not in base CI).
- Full 14-scenario E2E + axe pass and human acceptance are release-time checks.
- pip-audit strict is blocked until the LangChain 1.x migration.

## Reproduce

```bash
git clone https://github.com/IlliaSator/dualis-rag.git
cd dualis-rag
make bootstrap
make up
make doctor
dualis ingest --manifest data/demo/manifest.equipment.yaml --base-dir data/demo/equipment
dualis ingest --manifest data/demo/manifest.operations.yaml --base-dir data/demo/operations
dualis ask 2>/dev/null || curl -s -X POST localhost:8000/query -H 'Content-Type: application/json' -d '{"query":"max temperature N-204"}'
```

## License

Code Apache-2.0; docs and demo data CC BY 4.0. See [LICENSE](../LICENSE) and [LICENSES.md](../LICENSES.md).