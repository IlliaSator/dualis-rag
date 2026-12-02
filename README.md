# DUALIS RAG

[![CI](https://github.com/IlliaSator/dualis-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/IlliaSator/dualis-rag/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/IlliaSator/dualis-rag)](https://github.com/IlliaSator/dualis-rag/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

> **Two handbooks. One verifiable answer.**

[Русский](README.ru.md) · [Docs](https://illiasator.github.io/dualis-rag/)

Citation-first RAG over **two independent handbooks** (`equipment`, `operations`)
that never blends them. Every claim cites the exact source fragment; conflicts are
surfaced and resolved by an explicit precedence rule; insufficient evidence
produces an honest abstention.

## Highlights

- **Verifiable** — every answer cites real source fragments (no invented quotes).
- **Dual-source** — handbooks stay separate; no silent mixing.
- **Conflict-aware** — disagreements resolved by precedence, never averaged.
- **Agentic** — LangGraph orchestration + nested read-only CrewAI (deep mode) + CRAG policy.
- **Bring your own LLM & data** — OpenAI-compatible provider; Markdown/CSV/PDF.

## Quick start

Requirements: Docker (daemon running), `uv`, `make`, Python 3.12, Node 22 + pnpm.

```bash
# 1) Start the Docker daemon (one-time)
#   Windows/macOS: launch Docker Desktop
#   Linux:         sudo systemctl start docker
docker info

# 2) Start the stack (containers) and verify
make bootstrap
make up          # docker compose up -d --build (postgres, redis, qdrant, neo4j, api, worker, web)
make doctor      # 7/7

# 3) Load the demo corpus
uv run dualis ingest --manifest data/demo/manifest.equipment.yaml  --base-dir data/demo/equipment
uv run dualis ingest --manifest data/demo/manifest.operations.yaml --base-dir data/demo/operations
```

Open **http://localhost:3000** (English default; RU via the language switcher).

> `make up` starts the containers; the Docker **daemon** must already be running.

## Usage

- **Web** — `http://localhost:3000`: chat with citations and a conflict block.
- **CLI** — `uv run dualis search --query "..."`, `uv run dualis stats`, `uv run dualis eval`.
- **API** — `http://localhost:8000`: `POST /query`, `GET /query/stream` (SSE), `/health/ready`, `/metrics`.

```bash
curl -s -X POST localhost:8000/query -H 'Content-Type: application/json' \
  -d '{"query":"compare maintenance interval for N-204"}'
```

## LLM (brain) & your data

- **Connect a real LLM:** set `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `EMBEDDING_MODEL` in `.env` — the adapter is implemented (OpenAI-compatible). See [docs/llm.md](docs/llm.md).
- **Use your own documents:** create a per-handbook manifest and `uv run dualis ingest`. See [docs/bring-your-own-data.md](docs/bring-your-own-data.md).

## Architecture

| Concern | Technology |
|---|---|
| Vector search (dense + sparse) | Qdrant |
| Graph (entities, facts, conflicts) | Neo4j |
| Orchestration | LangGraph |
| Deep investigation | CrewAI (nested, read-only) |
| API / UI | FastAPI (SSE) / Next.js (EN default, RU) |
| Source of truth | PostgreSQL |

## Development

```bash
make verify-fast   # ruff + format + mypy + unit tests
make test          # full suite
```

## Docs & license

- [Docs site](https://illiasator.github.io/dualis-rag/) · [Specification](docs/TECHNICAL_SPECIFICATION.md) · [Plan](docs/plan.md) · [ADRs](docs/adr/README.md) · [Runbooks](docs/runbooks/deployment.md)
- Code: [Apache-2.0](LICENSE) · Docs & demo data: CC BY 4.0 · [Third-party licenses](LICENSES.md)