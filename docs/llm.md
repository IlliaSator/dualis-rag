# Connect the LLM (brain)

The pipeline runs **offline by default** (deterministic hashing embedder +
rule-based grader + extractive answers) so the demo works without keys. To use a
real "brain", set the provider in `.env` (read by `config/settings.py`):

```bash
LLM_BASE_URL=https://api.openai.com/v1   # OpenAI-compatible; Ollama: http://localhost:11434/v1
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
EMBEDDING_MODEL=BAAI/bge-m3
RERANKER_MODEL=BAAI/bge-reranker-v2-m3
```

## What is implemented

- `src/dualis/llm/provider.py` — `ChatPort` + `OpenAICompatClient`
  (`POST {LLM_BASE_URL}/chat/completions`; works with OpenAI, Ollama, vLLM).
- `src/dualis/llm/embeddings.py` — `BgeM3Embedder` (`POST {LLM_BASE_URL}/embeddings`).
- `src/dualis/orchestrator/factory.py` — uses real LLM + embeddings when
  `LLM_API_KEY` is set; otherwise the offline `HashingEmbedder`.

## Answer synthesis & citation safety

The `answer` node asks the LLM to answer **only** from the provided evidence and
to cite each claim with `[evidence_id]`. Every marker is verified against real
evidence; invented ids fall back to the extractive answer. The LLM never writes
to the DB and never generates Cypher.

## Notes

- `EMBEDDING_MODEL` must be served by the same OpenAI-compatible endpoint (or set
  it to a model that endpoint provides, e.g. `text-embedding-3-large`).
- The reranker (`RERANKER_MODEL`) is reserved; MMR reranks by default.
- Without `LLM_API_KEY` the system stays fully functional in offline mode.