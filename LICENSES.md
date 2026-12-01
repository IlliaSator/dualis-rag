# Third-Party Licenses

DUALIS RAG code is licensed under Apache-2.0 (see [LICENSE](LICENSE)).
Documentation and demo data are licensed under CC BY 4.0 (see
[data/demo/LICENSE](data/demo/LICENSE)).

This project depends on third-party open-source components. The full, exact list
with versions is pinned in [`uv.lock`](uv.lock) and
`apps/web/pnpm-lock.yaml`. Major dependencies and their licenses:

| Component | License | Notes |
|---|---|---|
| FastAPI / Starlette | MIT | API framework |
| Pydantic | MIT | Data validation |
| LangChain | MIT | LLM/RAG integration |
| LangGraph | MIT | Orchestration |
| CrewAI | MIT | Nested role-based agents |
| Qdrant client | Apache-2.0 | Vector store client |
| Neo4j driver | Apache-2.0 | Graph store client |
| PostgreSQL | PostgreSQL License | Relational DB |
| Redis | RSALv2 / SSPLv1 | Cache/queue |
| Next.js / React | MIT | Web UI |
| BAAI/bge-m3 | MIT | Embeddings (weights not committed) |
| BAAI/bge-reranker-v2-m3 | Apache-2.0 | Reranker (weights not committed) |

Model weights are **not** committed to this repository. Each model is downloaded
at runtime from a pinned revision and its license must be verified before use.

If you believe a dependency's license is incompatible with Apache-2.0 core,
please open an issue.