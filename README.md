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

## What problem it solves

Most RAG demos do one of three bad things: they **hallucinate**, they **blend
multiple sources into one answer**, or they **cannot prove** where an answer came
from. DUALIS RAG is built to avoid all three:

- **Verifiable** — every claim cites an exact source fragment (no invented quotes).
- **Dual-source** — `equipment` and `operations` stay separate; the answer never
  silently mixes them.
- **Conflict-aware** — disagreements are surfaced and resolved by an explicit
  precedence rule, not averaged.
- **Honest** — insufficient evidence produces an abstention or a clarifying
  question instead of a guess.

## Where to use it

- **Industrial / technical support** — equipment manuals + operations procedures
  (the demo domain: pumps, compressors, maintenance, permits, safety).
- **Compliance / regulated Q&A** — two rulebooks (e.g. policy + regulation) that
  must be answered with citations and conflict handling.
- **Reference architecture** — a working template for a citation-first,
  multi-source agentic RAG built on LangGraph + CrewAI + CRAG + Qdrant + Neo4j.
- **Research / education** — study orchestration, nested agents, CRAG and
  verifiable citations end-to-end.

It is a **demonstration / reference implementation**, not a turnkey SaaS.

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

Requirements: Docker + Docker Compose (running), `uv`, `make`, Python 3.12, Node 22 + pnpm (or run the commands manually).

**Install & start Docker** (one-time):
- **Windows / macOS:** install Docker Desktop and launch it (Start menu / Applications).
- **Linux:** install Docker Engine, then start the daemon:
  ```bash
  sudo systemctl start docker      # start now
  sudo systemctl enable docker     # optional: start on boot
  ```

Verify the daemon is running:
```bash
docker info
docker compose version
```

Then:
```bash
make bootstrap   # install uv deps (+ pnpm deps for web)
make up          # start postgres, redis, qdrant, neo4j, api, worker, web
make doctor      # verify health -> 7/7
```

> `make up` runs `docker compose up -d --build` (starts the **containers**). The Docker **daemon** must already be running (see above) — `docker compose up` does not start the daemon itself.

Run the CLI via `uv run dualis ...` (or activate `.venv` first). Load the demo corpus:
```bash
uv run dualis ingest --manifest data/demo/manifest.equipment.yaml  --base-dir data/demo/equipment
uv run dualis ingest --manifest data/demo/manifest.operations.yaml --base-dir data/demo/operations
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
uv run dualis search --query "max temperature N-204"
uv run dualis stats
uv run dualis eval --dataset data/eval/questions.jsonl
uv run dualis admin rollback --handbook equipment --to-run <run_id>   # requires admin token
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

## Connect the LLM (brain)

The pipeline runs offline by default (deterministic hashing embedder + rule-based
grader + extractive answers) so the demo works without keys. To use a real
"brain", set the provider in `.env` (already read by `config/settings.py`):

```bash
LLM_BASE_URL=https://api.openai.com/v1   # OpenAI-compatible; Ollama: http://localhost:11434/v1
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
EMBEDDING_MODEL=BAAI/bge-m3
RERANKER_MODEL=BAAI/bge-reranker-v2-m3
```

The provider adapter is implemented (`src/dualis/llm/provider.py`,
`src/dualis/llm/embeddings.py`): set the env above and the system uses the LLM
for answer synthesis (every `[evidence_id]` marker is verified against real
evidence; invented ids fall back to the extractive answer) and `bge-m3`
embeddings. Without `LLM_API_KEY` it runs in the offline deterministic mode.
The LLM never writes to the DB and never generates Cypher.

> `EMBEDDING_MODEL` must be served by the same OpenAI-compatible endpoint (or set
> it to a model that endpoint provides, e.g. `text-embedding-3-large`). The
> reranker (`RERANKER_MODEL`) is reserved; MMR is used by default.

## Bring your own data

The demo corpus (pumps, compressors, failure codes, permits) is **synthetic** — it
exists only to show citations, conflicts and cross-handbook links. Replace it with
your own data:

1. Create a **manifest** per handbook (YAML):
   ```yaml
   handbook:
     id: equipment            # or operations
     title: My Equipment Handbook
     authority: primary
     owner: Engineering
     default_acl: [demo-users]
     language: en             # en | ru | multi
     profile: equipment_profile   # or operations_profile
     source: { type: local, path: data/my/equipment }
   documents:
     - doc_id: my-manual-1
       file: manual.md        # .md | .csv | .pdf (text layer)
       title: My Manual
       doc_type: manual
       version: "1.0"
       effective_from: 2025-01-01
       language: en
       authority: primary
       acl_groups: [demo-users]
   ```
2. Put the files in the directory and ingest:
   ```bash
   uv run dualis ingest --manifest path/to/manifest.yaml --base-dir path/to/files
   ```
3. Repeat for the second handbook, then ask questions (web/CLI/API).

Re-ingesting the same manifest is **idempotent** (no duplicates); a new ingest
creates a new version and switches the alias atomically (rollback supported).
Supported formats: Markdown, CSV, PDF (with a text layer). DOCX/HTML/XLSX are
planned. Units, tables and conditions are preserved; low-quality tables are
quarantined.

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

## Limitations & troubleshooting

- **Offline by default** — without `LLM_API_KEY` the system uses a deterministic
  hashing embedder + rule grader + extractive answers (no real LLM). Set `LLM_*`
  for real AI (see above).
- **Reranker reserved** — `RERANKER_MODEL` is config-only; MMR reranks by default.
- **Docker daemon must be running** — `make up`/`make doctor` fail otherwise
  (`doctor` reports `degraded`).
- **Ports** — web `3000`, api `8000`, postgres `5432`, qdrant `6333`, neo4j `7474/7687`.
- **Formats** — Markdown, CSV, PDF (text layer); DOCX/HTML/XLSX planned.
- **CrewAI** — real runs are gated behind the `stack` extra; the core path is LangGraph.

## License

- Code: [Apache-2.0](LICENSE)
- Documentation and demo data: CC BY 4.0 (see [`data/demo/LICENSE`](data/demo/LICENSE))

See [`LICENSES.md`](LICENSES.md) for third-party licenses.