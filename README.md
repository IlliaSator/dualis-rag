# DUALIS RAG

[![CI](https://github.com/IlliaSator/dualis-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/IlliaSator/dualis-rag/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/IlliaSator/dualis-rag)](https://github.com/IlliaSator/dualis-rag/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

> **Two handbooks. One verifiable answer.**

[Русская версия](README.ru.md) · [Documentation](https://illiasator.github.io/dualis-rag/)

DUALIS RAG (Dual-Source Agentic RAG) is a citation-first RAG system that answers
questions over **two independent handbooks** without ever blending them:

- **Handbook A — `equipment`**: equipment, parameters, failure codes, parts.
- **Handbook B — `operations`**: procedures, permits, roles, maintenance schedules, safety.

Every factual statement carries a **verifiable citation** to the exact source
fragment. When the handbooks disagree, the system surfaces the conflict,
classifies it, and applies an explicit precedence rule (it never averages). When
evidence is insufficient, it abstains.

## How it works

```text
question -> analyze (intent, entities, language)
         -> retrieve (Qdrant dense+sparse, Neo4j graph/facts) -> RRF + rerank
         -> CRAG grade (sufficient / partial / insufficient / conflict)
         -> answer with citations  |  refine  |  clarify  |  abstain
```

- **LangGraph** owns the process (state, checkpoints, streaming).
- **CrewAI** is a nested, read-only investigator for `deep` questions only.
- **CRAG** is a policy (sufficiency grading + corrective actions), not a library.
- **Qdrant** (vectors) and **Neo4j** (graph/facts/conflicts) are derived indices;
  **Postgres** is the source of truth.

## Quick start

Requirements: Docker + Docker Compose, `uv`, `make` (or run the commands manually).

```bash
make bootstrap   # install uv deps (+ pnpm deps for web)
make up          # start postgres, redis, qdrant, neo4j, api, worker, web
make doctor      # verify health -> 7/7
```

Load the demo corpus (two handbooks):

```bash
dualis ingest --manifest data/demo/manifest.equipment.yaml  --base-dir data/demo/equipment
dualis ingest --manifest data/demo/manifest.operations.yaml --base-dir data/demo/operations
```

Open the web UI at **http://localhost:3000** and ask a question in English
(default) or switch to Russian with the language switcher.

## Usage

### Web UI
- Ask a question; each answer shows **citations** with verbatim quotes.
- Conflicts are shown as a **conflict block**.
- Switch language with the **EN | RU** switcher (persisted; the dialog is kept).

### CLI
```bash
dualis search --query "max temperature N-204"
dualis stats
dualis eval --dataset data/eval/questions.jsonl
dualis admin rollback --handbook equipment --to-run <run_id>   # requires admin token
```

### HTTP API (FastAPI, http://localhost:8000)
```bash
curl -s localhost:8000/health/ready
curl -s -X POST localhost:8000/query \
  -H 'Content-Type: application/json' \
  -d '{"query":"compare maintenance interval for N-204"}'
curl -s localhost:8000/metrics        # Prometheus counters
# SSE stream:
curl -N "localhost:8000/query/stream?query=vibration%20inspection"
```

## Architecture at a glance

| Concern | Technology |
|---|---|
| Vector search (dense + sparse) | Qdrant |
| Graph (entities, facts, conflicts) | Neo4j |
| Orchestration | LangGraph |
| Deep investigation | CrewAI (nested, read-only) |
| API | FastAPI (async, SSE) |
| UI | Next.js (English default, Russian on demand) |
| Relational source of truth | PostgreSQL |

## Repository layout

```text
src/dualis/        Python package (contracts, config, ingestion, retrieval, graph,
                   crag, orchestrator, crew, api, evaluation, worker)
apps/web/          Next.js UI (English default, Russian on demand)
prompts/           Versioned prompt templates (never inline in code)
config/            YAML configuration (retrieval, crag, crew, ontology, pricing, ...)
data/demo/         Synthetic demo corpus (CC BY 4.0)
data/eval/         Evaluation questions and gold evidence
tests/             unit / integration / e2e / security
docs/              Documentation, ADRs, agent protocol, runbooks
scripts/           agent_ship, doctor, gen_eval, loadtest, backup/restore
infra/             Docker assets
```

## Development

```bash
make verify-fast   # ruff + format check + mypy + unit tests
make verify        # full checks
make test          # full test suite
```

## Documentation

- [Docs site](https://illiasator.github.io/dualis-rag/) (MkDocs, GitHub Pages)
- [Specification](docs/TECHNICAL_SPECIFICATION.md) — normative requirements
- [Plan](docs/plan.md) — phases and exit criteria
- [ADRs](docs/adr/README.md) — architecture decisions
- [Runbooks](docs/runbooks/deployment.md) — deployment, rollback, incident, backup

## Language policy

English is the default for the UI, answers, README and docs. Russian is a fully
supported locale enabled explicitly via the `LanguageSwitcher` or `locale=ru`.
Citation quotes always remain in the original source language.

## License

- Code: [Apache-2.0](LICENSE)
- Documentation and demo data: CC BY 4.0 (see [`data/demo/LICENSE`](data/demo/LICENSE))

See [`LICENSES.md`](LICENSES.md) for third-party licenses.