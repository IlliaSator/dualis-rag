# Changelog

All notable changes to DUALIS RAG are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-12-02

### Added — Phase 8 (Release)

- GHCR release workflow (api/web/worker images) + GitHub Release on `v*` tags.
- MkDocs Material docs site + GitHub Pages workflow; README badges.
- Version bumped to 1.0.0; final report (`docs/final-report.md`).

### Added — Phase 7 (Eval/Hardening)

- 150-question eval set (deterministic generator + gold) and MRR/precision@k metrics.
- Prometheus `/metrics` (query/abstain/conflict/feedback counters) + load test script.
- CI security job: bandit (strict) + pip-audit (informational).
- Runbooks (deployment, rollback, incident, backup-restore) + backup/restore scripts.

### Added — Phase 6 (API/UI product)

- API hardening: X-Trace-Id, sliding-window rate limit (429), Idempotency-Key
  cache, Problem+trace handler, CORS, bearer auth + admin guard.
- /feedback and /admin/stats + /admin/reindex endpoints.
- Next.js chat UI (App Router, next-intl): English default + Russian switch,
  citations with verbatim quotes, conflict note, a11y (axe) + Playwright E2E.
- web/worker Dockerfiles + compose services.

### Added — Phase 5 (CrewAI deep investigation)

- Nested, read-only CrewAI investigator (lead/equipment/operations/auditor roles).
- ReadonlyTools (search/fact/path): tenant-scoped, size/time-limited, no writes.
- Report validation (no invented evidence ids) + cost/iteration/tool budgets.
- Fallback to the balanced path (`crew_fallback`) on any error/limit/invalid report.
- CrewAIRunner lazily imports crewai (stack extra); import-linter forbids recursion.

### Added — Phase 4 (LangGraph orchestrator)

- LangGraph state machine: analyze -> retrieve -> grade (CRAG + bounded refine)
  -> answer -> persist, with a conditional edge (out-of-scope/meta skip retrieval).
- QueryState, token/iteration Budget, injected OrchestratorDeps.
- Checkpointer (MemorySaver) for resume; per-node SSE streaming.
- Query API: POST /query (FinalAnswer) and GET /query/stream (SSE); HITL skeleton.
- LangGraph + LangChain-core promoted to core dependencies.

### Added — Phase 3 (CRAG)

- Rule-based sufficiency grader (entities, numeric value, procedure step coverage).
- 7-row decision table → answer / refine / reframe / clarify / abstain.
- Bounded refinement loop with iteration and token budgets.
- Cross-handbook conflict detection (unit/interval/threshold/version) and
  explicit precedence resolution (never averages).
- Abstention + clarification, CRAG metrics (precision, over-refinement, abstention).
- CragPipeline with structured trace; 4-type conflict fixtures; live integration test.

### Added — Phase 2 (retrieval)

- Query analysis (rule-based intent/complexity/source routing, EN/RU detection).
- Dense + sparse Qdrant search, source-aware RRF fusion, per-source quotas.
- Cross-encoder-style MMR reranker over an EmbeddingPort (lexical fallback).
- Graph entity linking and fact evidence with `source_chunk_id` provenance.
- Token-budgeted context pack and structured retrieval trace.
- `dualis search` and `dualis eval` CLI commands.
- Mini-eval dataset (30 questions) with Recall@20/Recall@5/nDCG@10 report.

### Added — Phase 1 (ingestion)

- Contracts (manifest, document, section, chunk, entity, fact, conflict) and
  deterministic UUIDv5 identifiers with normalized content hashing.
- PostgreSQL source of truth: SQLAlchemy 2 async models, tenant-scoped
  repository (idempotent upserts, atomic index activation), Alembic migration.
- Qdrant adapter: per-version dense+sparse collections, payload indexes, aliases.
- Neo4j adapter: constraints, staged ingestion graph, activation/rollback,
  parameterized cross-handbook bridge query.
- Parsers (Markdown, CSV, PDF) + conservative normalization.
- Structure-aware chunking profiles (equipment/operations) that never split tables.
- Rule-based entity/fact extraction (parameter, failure_code, interval,
  procedure_step, role_requirement).
- Ingestion pipeline (parse→chunk→extract→stage→validate→activate/rollback) with
  a deterministic HashingEmbedder port for tests/offline demo.
- Typer CLI: `dualis ingest`, `dualis reindex`, `dualis stats`,
  `dualis admin rollback`.
- Mini demo corpus (3 equipment + 3 operations) with a deliberate interval
  conflict and an F-204 → OPS-P-017 cross-handbook link.
- Integration tests: idempotent dual ingest, graph bridge, rollback.

### Added — Phase 0 (bootstrap)

- Repository hygiene: Apache-2.0 code license, English-first `README.md` with
  `README.ru.md`, `.gitignore`, `.gitattributes`, `.editorconfig`.
- Normative specification copied to `docs/TECHNICAL_SPECIFICATION.md` and a phase
  plan in `docs/plan.md`.
- ADR-0001..0005 (tech stack, Qdrant, Neo4j, CrewAI isolation, English-first locale).
- Python tooling: `uv`-managed 3.12 project, Ruff, mypy (strict), pytest.
- Health endpoints `/health/live` and `/health/ready` with contract tests.
- Docker Compose (Postgres, Redis, Qdrant, Neo4j, API) with healthchecks, plus a
  pinned Dockerfile, `.env.example` and a Makefile (`bootstrap`/`up`/`doctor`/`verify-fast`).
- Pre-commit hooks (ruff, format, mypy, gitleaks, hygiene).
- GitHub Actions CI (lint + unit + guarded web build) and a dependency-spike job.
- Agent ship tooling (`scripts/agent_ship.py`, `.ps1`, `verify_remote_sync.sh`) and
  `docs/agent-protocol.md`.

[Unreleased]: https://github.com/IlliaSator/dualis-rag/compare/main...agent/phase-0-bootstrap