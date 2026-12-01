# ADR-0001: Technology Stack

- **Status:** Accepted
- **Date:** 2026-12-01
- **Deciders:** Agent-executor, product owner
- **Phase:** 0

## Context

DUALIS RAG needs a stack that supports: a typed, async HTTP/SSE API; a
deterministic query orchestrator with checkpointing and HITL; a nested
role-based investigator for hard cross-handbook questions; a vector store with
dense + sparse search and version aliases; a graph store for entities, facts and
conflicts; a relational source of truth for metadata and runs; and a modern web
UI that is English-first with a Russian switch.

The stack must be reproducible (lockfiles), replaceable per provider, and must
not lock the project to a single LLM vendor. It must run on a 4 vCPU / 16 GB
reference machine without a GPU.

## Decision

- **Language:** Python 3.12 (async, typing, LLM/RAG ecosystem).
- **Package manager:** `uv` with a committed `uv.lock`.
- **API:** FastAPI + Uvicorn; Pydantic v2 for all public schemas; `sse-starlette` for streaming.
- **Orchestration:** LangGraph (single external orchestrator).
- **Nested agents:** CrewAI, only in `deep` mode (see ADR-0004).
- **Integration:** LangChain (loaders, documents, embeddings, retrievers, prompts, tools, callbacks).
- **Vector DB:** Qdrant (see ADR-0002).
- **Graph DB:** Neo4j 5.x (see ADR-0003).
- **Relational DB:** PostgreSQL 16 + SQLAlchemy 2 async + Alembic.
- **Queue/cache/limits:** Redis 7 + Celery.
- **Embeddings/reranker:** `BAAI/bge-m3` and `BAAI/bge-reranker-v2-m3` (pinned revision), local CPU capable.
- **Parsing:** Docling (+ pypdf fallback) for PDF; markdown-it-py, trafilatura/BeautifulSoup, python-docx, polars/openpyxl.
- **Units / fuzzy / retry:** `pint`, `rapidfuzz`, `tenacity`.
- **Web:** Next.js + React + TypeScript, next-intl, Tailwind + shadcn/ui, TanStack Query + Zod, Cytoscape.js.
- **Observability:** OpenTelemetry + Langfuse (optional) + Prometheus, structlog.
- **Testing:** pytest (+ asyncio, respx, testcontainers, hypothesis); Vitest + Testing Library + Playwright + axe.
- **CI/CD:** GitHub Actions; images to GHCR; docs via MkDocs Material.

## Consequences

- The stack is larger than a single-file demo, but each piece maps to a distinct
  architectural concern (§9.6). The modular monolith keeps operational cost low.
- Version policy: exact pins in `uv.lock` / `pnpm-lock.yaml`; major upgrades of
  LangChain/LangGraph/CrewAI require a dedicated PR + ADR + full eval (§10.2).
- GPU is optional; CPU profile remains fully functional.
- No `latest` images in production; images pinned by version/digest.