# ADR-0002: Qdrant as the Vector Store

- **Status:** Accepted
- **Date:** 2026-12-01
- **Deciders:** Agent-executor, product owner
- **Phase:** 0

## Context

The retrieval layer needs semantic (dense) and lexical (sparse) search over
fragments, with hard tenant/source isolation, versioned re-indexation with
atomic activation and rollback, and payload filtering (tenant, handbook, ACL,
effective dates, status). The two handbooks must remain in separate collections
so they are never blended. Alternatives considered: Pinecone/Weaviate (hosted or
heavy, less convenient local aliases/snapshots), pgvector (no native sparse +
alias workflow), Elasticsearch (lexical only, weak vectors).

## Decision

- Use **Qdrant** as the vector store.
- One physical collection per handbook per version: `hb_equipment_v{run_short}`,
  `hb_operations_v{run_short}`, with stable aliases `hb_equipment_active` /
  `hb_operations_active`.
- Named vectors: `dense` (1024-dim Cosine, HNSW m=16, ef_construct=128) and
  `sparse` (on-disk index).
- Payload indexes on `tenant_id`, `handbook_id`, `doc_id`, `doc_type`, `language`,
  `authority`, `status`, `effective_from`, `effective_to`, `section_path`,
  `acl_groups`, `ingestion_run_id`, `chunk_type`.
- Point ID = deterministic `chunk_id` (UUIDv5), so re-ingest is idempotent.
- Activation = atomic alias switch; rollback = switch alias back. Old versions
  kept for a grace period (N-2).
- Hybrid fusion (RRF, k=60) is implemented in the application layer so the
  contract does not depend on a specific Qdrant Query API capability.

## Consequences

- Re-indexation is cheap and safe: build a new collection, validate, then flip
  the alias. No partial index is ever active.
- `equipment` and `operations` may have different active `run_id`s; each query
  records an `index_snapshot`. Inconsistent snapshots yield `503 INDEX_INCONSISTENT`.
- Qdrant being unavailable is a critical failure: the API returns 503 and never
  fabricates an answer (no vector path = no citations = no answer).
- Snapshots enable backup/restore before activation.