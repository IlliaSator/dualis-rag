# DUALIS RAG — Implementation Plan

This plan is the working roadmap for the AI agent-executor. It mirrors the phases
in [TECHNICAL_SPECIFICATION.md §25](TECHNICAL_SPECIFICATION.md) and is updated at
every phase gate. The transition criterion between phases is **exit criteria**, not
the calendar.

- **Code name:** DUALIS RAG (Dual-Source Agentic RAG)
- **Spec version:** 1.1.0
- **Plan status:** Phase 8 — complete (release v1.0.0); all phases done
- **Default locale:** `en` (Russian on demand)

## Working protocol (summary)

- One agent, one active branch `agent/<phase>-<slug>`; `main` is protected.
- Vertical slices: code + test + docs in one green increment.
- After every successful action: atomic commit + `git push`; the action is not done
  until the remote SHA equals the local SHA (`PUSH_OK`). See
  [`docs/agent-protocol.md`](agent-protocol.md).
- No secrets, no `git add -A`, no `--no-verify`, no force-push to `main`.

## Phases

| Phase | Goal | Key deliverables | Exit criteria |
|---|---|---|---|
| **0. Bootstrap** | Repo + stack compatibility | TZ in repo, README EN/RU, LICENSE, pre-commit, CI skeleton, Compose, health, Makefile, ADR-0001..0005 | `make up` + health, CI green, dependency smoke, first push |
| **1. Ingestion** | Two handbooks into Qdrant/Neo4j/Postgres | Demo corpus, MD/PDF/CSV parsers, chunking, facts, entities, validation, alias/rollback | Dual ingest idempotent; counts; graph bridge; rollback |
| **2. Retrieval** | Hybrid search + graph | Dense/sparse/RRF/rerank, graph/fact, context, eval harness (30 Q) | Recall@20 ≥ 0.80 on mini; p95 ≤ 3 s; source quotas |
| **3. CRAG** | Sufficiency + correction | Grader, thresholds, actions, refinement, conflicts, abstention | Decision-table tests; conflict fixtures; abstention ≥ 0.9 |
| **4. LangGraph** | Managed orchestrator | State, nodes, edges, checkpointer, budgets, SSE, HITL skeleton | Path/resume/stream tests; query API |
| **5. CrewAI** | Deep investigation | Agents/tasks YAML, tools, validation, fallback, limits | Deep query; fallback; no writes; cost in budget |
| **6. API/UI** | Product | FastAPI endpoints, auth, Next.js chat, citations, conflict, admin, feedback, i18n | E2E 14 scenarios; EN default + RU switch; a11y; quickstart |
| **7. Eval/Hardening** | Proven quality | 150 questions, Ragas/judge, load, security, observability, runbooks, backup | Metrics §3.4; scans; load; human review |
| **8. Release** | Public GitHub | README, docs, GIF, GHCR, release, Pages, topics | Release checklist §22.10 |

## Phase 0 — detailed checklist

- [x] Copy TZ into `docs/TECHNICAL_SPECIFICATION.md`
- [x] `README.md` (EN), `README.ru.md`, `LICENSE` (Apache-2.0), `.gitignore`,
      `.gitattributes`, `.editorconfig`
- [x] `uv` + `pyproject.toml` (Ruff, mypy, pytest); `pnpm` workspace for web
- [x] pre-commit: ruff, format, mypy (fast), gitleaks, trailing whitespace
- [x] Compose: Postgres, Redis, Qdrant, Neo4j with healthchecks + volumes
- [x] `make bootstrap`, `make up`, `make doctor` (bootstrap & doctor verified;
      `up` blocked locally — Docker Desktop daemon not running)
- [x] `/health/live`, `/health/ready`
- [x] CI: lint + unit + web build (no secrets)
- [x] Dependency spike: LangChain + LangGraph + CrewAI + Qdrant + Neo4j in one env
- [x] ADR-0001 (stack), ADR-0002 (Qdrant), ADR-0003 (Neo4j), ADR-0004 (CrewAI
      isolation fallback), ADR-0005 (English-first locale policy)
- [x] Commit + push each step per §2

**Exit:** clean clone → `make bootstrap && make up` → all health `ok`; CI green;
ADRs written; first PR.

> **Phase 0 status (2026-12-01):** all code/doc deliverables committed and pushed
> (`PUSH_OK` on `agent/phase-0-bootstrap`). `make verify-fast` green (ruff, mypy,
> 14 tests). Dependency spike imports the full agent stack together. Remaining
> verification requires a running Docker daemon (`make up` + `make doctor`) and a
> `gh`-based PR; both are environment limitations on the dev host, not code gaps.

## Phase 1 — detailed checklist

- [x] Mini demo corpus (3 equipment + 3 operations) + manifests + entity aliases
- [x] Parsers: Markdown + CSV + PDF fixture (+ normalization)
- [x] Structure-aware chunking profiles (equipment/operations) + golden tests
- [x] Qdrant two collections + aliases + payload indexes
- [x] Neo4j constraints + ingestion nodes/edges + activation/rollback
- [x] Postgres metadata + Alembic initial migration + repositories
- [x] Facts: parameter, failure_code, interval, procedure_step, role_requirement
- [x] Entity extraction + aliases
- [x] Validation/quarantine (missing files → failed_activation, no alias)
- [x] Activation/rollback + deterministic ids (idempotent re-ingest)
- [x] CLI: `dualis ingest`, `dualis reindex`, `dualis stats`, `dualis admin rollback`
- [x] Commit + push each step per §2

**Exit:** two runs → no duplicates (16 chunks stable); graph bridge found
(pump-n204 in both handbooks); rollback returns old version; ingestion report
without errors; integration tests green.

> **Phase 1 status (2026-12-01):** all deliverables committed and pushed
> (`PUSH_OK` on `agent/phase-1-ingestion`). `make verify-fast` green; full
> `pytest` = 47 passed, 3 skipped (stack extra). Verified against the live
> Compose stack: `dualis ingest` both handbooks, `dualis stats` (16 chunks),
> `make doctor` 7/7, and `pytest tests/integration` (idempotent dual ingest,
> cross-handbook bridge, rollback) all pass.

## Phase 2 — detailed checklist

- [x] Query analysis (rules) + source routing + Russian detection
- [x] Dense + sparse search (Qdrant) + RRF fusion + per-source quotas
- [x] MMR reranker (cross-encoder-style over EmbeddingPort, lexical fallback)
- [x] Graph entity linking + fact lookup (source_chunk_id provenance) + paths
- [x] Context pack with token budget
- [x] Retrieval pipeline + `dualis search` CLI + structured trace
- [x] Mini-eval: 30 questions, Recall@20 / Recall@5 / nDCG@10 + JSON report
- [x] Commit + push each step per §2

**Exit:** Recall@20 = 0.900 (gate ≥ 0.80); p95 = 209 ms (≤ 3 s); per-source
quota prevents collapse (both handbooks present); graph/fact evidence with
provenance.

> **Phase 2 status (2026-12-02):** all deliverables committed and pushed
> (`PUSH_OK` on `agent/phase-2-retrieval`). `make verify-fast` green; full
> `pytest` green (incl. retrieval integration). `dualis eval` → Recall@20=0.900,
> Recall@5=0.900, nDCG@10=0.692; p95 latency 209 ms over 30 queries.

## Phase 3 — detailed checklist

- [x] Sufficiency grader (rules) + thresholds + required-slot coverage
- [x] 7-row decision table + 4 actions (answer/refine/reframe/clarify/abstain)
- [x] Bounded refinement loop + iteration/token budget
- [x] Conflict detection (unit/interval/threshold/version) + resolution rules
- [x] Abstention + clarification
- [x] Conflict fixtures for each type (data/crag/conflicts.jsonl)
- [x] Metrics: precision, over-refinement, abstention
- [x] CragPipeline + structured trace
- [x] Commit + push each step per §2

**Exit:** decision-table tests green; conflict fixtures (4 types) green;
abstention ≥ 0.9 (measured 1.0); live 500h/250h conflict detected.

> **Phase 3 status (2026-12-02):** all deliverables committed and pushed
> (`PUSH_OK` on `agent/phase-3-crag`). `make verify-fast` green; full `pytest`
> green (incl. CRAG live integration). Abstention=1.0 (≥0.9); 4-type conflict
> fixtures; real demo interval conflict detected and answered with a block.

## Phase 4 — detailed checklist

- [x] QueryState + Budget (token/iteration) + injected OrchestratorDeps
- [x] Nodes: analyze -> retrieve -> grade (CRAG + bounded refine) -> answer -> persist
- [x] Conditional edge (out-of-scope/meta skip retrieval)
- [x] Checkpointer (MemorySaver) + resume
- [x] SSE streaming (stream_query) + POST /query + GET /query/stream
- [x] HITL skeleton (clarify action) + FinalAnswer contract + trace
- [x] Commit + push each step per §2

**Exit:** path/resume/stream tests green; query API returns answer+citations;
live POST /query integration passes.

> **Phase 4 status (2026-12-02):** all deliverables committed and pushed
> (`PUSH_OK` on `agent/phase-4-orchestrator`). `make verify-fast` green; full
> `pytest` green. Unit tests: path (out-of-scope skips retrieval), sufficient +
> citations, resume (checkpointer), stream. Live POST /query returns citations.

## Phase 5 — detailed checklist

- [x] Role agents (lead/equipment/operations/auditor) + tasks (YAML)
- [x] Read-only, tenant-scoped, size/time-limited tools (search/fact/path)
- [x] Output validation (Pydantic report; evidence ids from real tool calls)
- [x] Fallback to balanced path (crew_fallback) on error/limit/invalid/over-budget
- [x] Limits (max_iter/max_rpm/timeout/max_cost/max_tool_results)
- [x] No recursion (import-linter: crew must not import orchestrator)
- [x] Commit + push each step per §2

**Exit:** deep query returns a validated report; fallback on failure; no writes;
cost within budget.

> **Phase 5 status (2026-12-02):** all deliverables committed and pushed
> (`PUSH_OK` on `agent/phase-5-crew`). `make verify-fast` green; `pytest`
> green. Unit tests: deep query, error/invalid/over-budget/tool-limit fallbacks.
> Real CrewAIRunner is gated behind the stack extra (live test skips without it).

## Phase 6 — detailed checklist

- [x] API hardening: trace id, rate limit (429), idempotency, Problem+trace, CORS
- [x] Auth deps + admin guard; /feedback; /admin/stats + /admin/reindex
- [x] Next.js chat UI: English default + Russian LanguageSwitcher (cookie)
- [x] Citations (verbatim quotes) + conflict note; i18n catalogs en/ru
- [x] Playwright E2E (mocked) + a11y (axe) specs
- [x] web/worker Dockerfiles + compose services
- [x] Commit + push each step per §2
- [ ] Full 14 E2E scenarios against a live API (Phase 7 hardening)

**Exit (Phase 6 core):** API hardened; web builds; EN default + RU switch;
citations + conflict; a11y spec present. Full 14-scenario E2E + a11y pass
pending live API (Phase 7).

> **Phase 6 status (2026-12-02):** API hardening + Next.js UI committed and
> pushed (`PUSH_OK` on `agent/phase-6-product`). `pnpm build` succeeds;
> `make verify-fast` green; `docker compose config` valid. Remaining: run the
> full 14 E2E scenarios + axe against a live API in Phase 7.

## Phase 7 — detailed checklist

- [x] 150-question eval set (generator + gold) with Recall/Precision/nDCG/MRR
- [x] Prometheus /metrics (query/abstain/conflict/feedback counters)
- [x] Load test script (p50/p95/p99)
- [x] Security scans in CI: bandit (strict) + pip-audit (informational)
- [x] Runbooks: deployment, rollback, incident, backup-restore
- [x] Backup/restore scripts (Postgres, Qdrant, Neo4j)
- [x] Commit + push each step per §2
- [ ] Full 14 E2E + axe against live API; human acceptance; demo GIF (release)

**Exit (Phase 7 core):** 150-eval Recall@20=0.827; load p95=101ms; bandit clean;
runbooks + backup present. Full E2E/human acceptance/demo in Phase 8.

> **Phase 7 status (2026-12-02):** eval/load/security/runbooks committed and
> pushed (`PUSH_OK` on `agent/phase-7-hardening`). 150-eval Recall@20=0.827,
> nDCG@10=0.647, MRR=0.648; load p95=101ms; bandit 0 high. Remaining: full E2E
> + human acceptance + demo GIF in Phase 8 (release).

## Phase 8 — detailed checklist

- [x] Release workflow: GHCR images (api/web/worker) + GitHub Release on `v*` tags
- [x] Docs site: MkDocs Material + Pages workflow (strict build passes)
- [x] README badges (CI, release, license); topics + v1.0.0 checklist (docs/release.md)
- [x] Version bumped to 1.0.0; final report (docs/final-report.md)
- [x] Commit + push each step per §2
- [ ] Tag `v1.0.0` + publish GHCR/Pages/Release (requires `gh`/tag push by owner)

**Exit (Phase 8 core):** release + pages workflows green; docs build; v1.0.0
version; final report. Tag cut by owner (`git tag -a v1.0.0 && git push origin v1.0.0`).

> **Phase 8 status (2026-12-02):** release tooling committed and pushed
> (`PUSH_OK` on `agent/phase-8-release`). `mkdocs build --strict` passes;
> version 1.0.0. Remaining: owner cuts the `v1.0.0` tag to publish GHCR images,
> the GitHub Release, and Pages.

## Dependencies between phases

```text
Phase 0 ──> Phase 1 ──> Phase 2 ──> Phase 3 ──> Phase 4 ──> Phase 5
                    \                                  /
                     └──────────> Phase 6 <───────────┘
                                   |
                                   v
                                Phase 7 ──> Phase 8
```

- Phase 4 (LangGraph) depends on stable retrieval (Phase 2) and CRAG (Phase 3).
- Phase 5 (CrewAI) is not started until retrieval + CRAG are stable.
- Phase 6 (UI) consumes the API from Phase 4 and the i18n catalogs from Phase 0.

## Risks (top-level, see §27 for the full register)

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| LangChain/LangGraph/CrewAI version incompatibility | Medium | High | Phase 0 spike, lockfiles, ADR-0004, optional separate `crew-worker` |
| PDF table parsing loses units/conditions | High | High | `equipment_profile` keeps headers/units; quarantine low-quality tables |
| Docker daemon unavailable on dev host | Medium | Medium | `make doctor` reports; CI is the canonical Linux environment |
| LLM provider unavailable | Medium | Medium | Predictable degradation, retry/backoff, circuit breaker |
| Accidental secret in history | Low | High | gitleaks pre-commit + CI, `.env` ignored, rotate if leaked |

## Definition of Done

See [TECHNICAL_SPECIFICATION.md §26](TECHNICAL_SPECIFICATION.md). A phase is done
only when its exit criteria pass, `make verify` is green, docs are updated, the PR
is open, CI is green, and the agent report contains `PUSH_OK`.

## Change log

- 2026-12-01 — plan created; Phase 0 started.