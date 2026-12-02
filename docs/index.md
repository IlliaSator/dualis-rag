# DUALIS RAG

**Two handbooks. One verifiable answer.**

DUALIS RAG (Dual-Source Agentic RAG) is a production-oriented demonstration of a
multi-agent, citation-first RAG system over two independent handbooks:

- **Handbook A — `equipment`:** equipment, parameters, failure codes, parts.
- **Handbook B — `operations`:** procedures, permits, roles, schedules, safety.

Every factual statement carries a **verifiable citation**. Cross-handbook
conflicts are surfaced and resolved by an explicit precedence rule (never
averaged). Insufficient evidence produces an honest abstention.

## Architecture

| Concern | Technology |
|---|---|
| Vector search (dense + sparse) | Qdrant |
| Graph (entities, facts, conflicts) | Neo4j |
| Orchestration | LangGraph |
| Deep investigation | CrewAI (nested, read-only) |
| API | FastAPI (async, SSE) |
| UI | Next.js (English default, Russian on demand) |

## Documentation

- [Specification](TECHNICAL_SPECIFICATION.md) — normative requirements.
- [Plan](plan.md) — phases, exit criteria, risks.
- [Agent Protocol](agent-protocol.md) — Git rules for the agent-executor.
- [ADRs](adr/README.md) — architecture decisions.
- [Runbooks](runbooks/deployment.md) — deployment, rollback, incident, backup.

## Quick start

```bash
make bootstrap
make up
make doctor
```

Open `http://localhost:3000`.