# DUALIS RAG

[![CI](https://github.com/IlliaSator/dualis-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/IlliaSator/dualis-rag/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/IlliaSator/dualis-rag)](https://github.com/IlliaSator/dualis-rag/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

> **Two handbooks. One verifiable answer.**

[Русская версия](README.ru.md)

DUALIS RAG (Dual-Source Agentic RAG) is a production-oriented demonstration of a
multi-agent, citation-first RAG system that answers questions over **two
independent handbooks** without ever blending them into a single index.

- **Handbook A — `equipment`:** equipment, parameters, failure codes, parts.
- **Handbook B — `operations`:** procedures, permits, roles, maintenance schedules, safety.

Every factual statement in an answer carries a **verifiable citation** back to the
exact source fragment. When the two handbooks disagree, the system surfaces the
conflict, classifies it, and applies an explicit precedence rule instead of
averaging the numbers. When evidence is insufficient, it abstains.

> **Status:** Phase 0 (bootstrap). This repository is being built phase by phase.
> See [`docs/plan.md`](docs/plan.md) for the roadmap and [`docs/TECHNICAL_SPECIFICATION.md`](docs/TECHNICAL_SPECIFICATION.md)
> for the normative specification.

## Why two databases and two agent frameworks?

| Concern | Technology | Reason |
|---|---|---|
| Semantic + lexical fragment search | **Qdrant** | Dense + sparse vectors, payload filters, version aliases |
| Entities, facts, multi-hop links, conflicts | **Neo4j** | Graph knowledge is a different shape of knowledge, not a copy of the vectors |
| Query orchestration | **LangGraph** | Deterministic state machine: state, checkpoints, branching, HITL, streaming |
| Deep cross-handbook investigation | **CrewAI** | Role-based team, invoked only in `deep` mode, read-only tools |
| Integration glue | **LangChain** | Loaders, documents, embeddings, retrievers, prompts, structured output |

`LangGraph` owns the process. `CrewAI` is a nested investigator, never a second
orchestrator. `CRAG` is a policy (sufficiency grading + corrective actions), not a library.

## Quick start

```bash
make bootstrap   # install uv deps + pnpm deps
make up          # docker compose: postgres, redis, qdrant, neo4j, api, worker, web
make doctor      # verify health of all services
```

Then open the web UI at `http://localhost:3000` and ask a question in English
(default) or switch to Russian with the language switcher.

## Repository layout

```text
src/dualis/        Python package (contracts, config, ingestion, retrieval, graph,
                   crag, orchestrator, crew, verification, api, evaluation, workers)
apps/web/          Next.js UI (English default, Russian on demand)
prompts/           Versioned prompt templates (never inline in code)
config/            YAML configuration (retrieval, crag, crew, ontology, pricing, ...)
data/demo/         Synthetic demo corpus (CC BY 4.0)
data/eval/         Evaluation questions and gold evidence
tests/             unit / contract / integration / e2e / security
docs/              Documentation, ADRs, agent protocol
scripts/           agent_ship, bootstrap, doctor, seed, eval
infra/             Docker, Postgres, Neo4j, Qdrant, Caddy assets
```

## Development

```bash
make verify-fast   # ruff + format check + mypy + targeted pytest
make verify        # full checks
make test          # full test suite
```

## Language policy

English is the default for the UI, answers, README and docs. Russian is a fully
supported locale enabled explicitly via the `LanguageSwitcher` or `locale=ru`.
Citation quotes always remain in the original source language.

## License

- Code: [Apache-2.0](LICENSE)
- Documentation and demo data: CC BY 4.0 (see [`data/demo/LICENSE`](data/demo/LICENSE))

See [`LICENSES.md`](LICENSES.md) for third-party licenses.