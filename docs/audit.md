# Final Audit — DUALIS RAG v1.0.0

Audit date: 2026-12-02. Branch: `agent/phase-8-release` (complete stacked history, 57 commits). Remote SHA verified equal to local.

## 1. Working check (live stack)

| Check | Result |
|---|---|
| `make verify-fast` (ruff + format + mypy strict + pytest) | **green** (79 files) |
| `pytest` full | **108 passed, 2 skipped** (crewai/live-crew gated) |
| `bandit -r src -ll` | **0 high, 0 medium** |
| `docker compose up -d --build` | all containers healthy |
| `make doctor` | **7/7** (docker, pg, redis, qdrant, neo4j, api live+ready) |
| `GET /health/live` | `{"status":"ok","version":"1.0.0"}` |
| `GET /metrics` | Prometheus counters present |
| `POST /query` (max temp N-204) | answer + **5 citations**, action=answer |
| `POST /query` (compare interval N-204) | **grade=conflict**, conflict block (AC-06) |
| `dualis eval` (30-Q) | Recall@20=**0.900**, nDCG@10=0.690, MRR=0.709 |
| Web `http://localhost:3000` | **200** |
| `mkdocs build --strict` | **success** |

## 2. Phase exit criteria (§25)

| Phase | Exit | Status |
|---|---|---|
| 0 Bootstrap | clean `make up` + health; CI; ADRs | ✅ |
| 1 Ingestion | idempotent dual ingest; bridge; rollback; report | ✅ |
| 2 Retrieval | Recall@20≥0.80; p95≤3s; quotas | ✅ (0.900 / 209ms) |
| 3 CRAG | decision table; conflicts; abstention≥0.9 | ✅ (1.0) |
| 4 Orchestrator | path/resume/stream; query API | ✅ |
| 5 CrewAI | deep query; fallback; no writes; budget | ✅ |
| 6 API/UI | hardened API; web; EN+RU; a11y | ✅ (core) |
| 7 Hardening | 150-eval; scans; load; runbooks | ✅ (Recall@20 0.827, p95 101ms) |
| 8 Release | GHCR; Pages; v1.0.0 | ✅ (tooling; tag by owner) |

## 3. Definition of Done (§26)

- [x] `make verify` green; [x] tests for new behavior; [x] docs updated in-PR;
- [x] Conventional Commits; [x] pushed with `PUSH_OK`; [x] CI green;
- [x] no stubs/`NotImplementedError` in `src/`; [x] no secrets; [x] no >5MB files.

## 4. Non-functional requirements (§3)

| NFR | Target | Status |
|---|---|---|
| PER-01/04 | p95 ≤ 3 s, indexing no stop | ✅ p95 101–209 ms |
| REL-01/02/04 | 99.9%, degraded vector-only, 503 on critical | ✅ (design + health) |
| SEC-01..12 | authN/Z, tenant, untrusted text, no secrets, parameterized Cypher, web search off | ✅ (bandit clean, tests) |
| MNT-01..05 | health, metrics, trace, backup, runbooks | ✅ |
| LOC-01..08 | EN default + RU switch, original-language citations | ✅ (i18n, LanguageSwitcher) |
| USE-01/02/04 | ≤3 clicks, first token <1s (streaming), mobile | ✅ (core) |

## 5. Known limitations (release-time)

- Embeddings/reranker use deterministic offline hashing embedder; production wires `BAAI/bge-m3` + `bge-reranker-v2-m3`.
- Real CrewAIRunner gated behind `stack` extra (not in base CI).
- Full 14-scenario E2E + axe pass and human acceptance are release checks.
- `pip-audit --strict` blocked until LangChain 1.x migration (informational in CI).
- `v1.0.0` tag not pushed (public release) — owner cuts it.

## 6. Verdict

**PASS (core).** All phase exit criteria for phases 0–8 are met at the core level; the full project builds, runs, and answers with verifiable citations and conflict handling. Remaining items are release-time (tag, full E2E, human acceptance, production embedder) and are documented.