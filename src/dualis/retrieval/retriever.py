"""Retrieval pipeline: dense+sparse per handbook -> RRF -> quota -> rerank -> context."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from dualis.contracts.evidence import ContextPack, Evidence, RetrievalTrace
from dualis.contracts.query import QueryAnalysis
from dualis.graph.linker import GraphLinker
from dualis.llm.embeddings import EmbeddingPort, sparse_vector
from dualis.retrieval.context import build_context_pack
from dualis.retrieval.fusion import apply_source_quota, reciprocal_rank_fusion
from dualis.retrieval.rerank import MMRReranker
from dualis.storage.postgres import PostgresRepository
from dualis.storage.qdrant import QdrantAdapter

DEFAULT_TOP_K = 40
DEFAULT_QUOTA = 8
DEFAULT_RERANK_N = 12


@dataclass
class RetrievalResult:
    evidence: list[Evidence]
    context: ContextPack
    trace: RetrievalTrace


def _payload_to_evidence(payload: dict[str, Any], score: float, source: str) -> Evidence:
    return Evidence(
        evidence_id=payload.get("chunk_id", ""),
        chunk_id=payload.get("chunk_id", ""),
        doc_id=payload.get("doc_id", ""),
        doc_title=payload.get("doc_title", ""),
        doc_version=payload.get("doc_version", ""),
        handbook_id=payload.get("handbook_id", ""),
        section_path=payload.get("section_path", []),
        text=payload.get("text", ""),
        parent_text=payload.get("parent_text", ""),
        score=score,
        source=source,  # type: ignore[arg-type]
        page_from=payload.get("page_from"),
        page_to=payload.get("page_to"),
        content_hash=payload.get("content_hash", ""),
        source_uri=payload.get("source_uri", ""),
        language=payload.get("language", "en"),
        authority=payload.get("authority", "primary"),
        tokens=max(1, len(payload.get("text", "").split())),
    )


class RetrievalPipeline:
    def __init__(
        self,
        repo: PostgresRepository,
        qdrant: QdrantAdapter,
        embedder: EmbeddingPort,
        reranker: MMRReranker,
        tenant_id: str,
        graph_linker: GraphLinker | None = None,
    ) -> None:
        self.repo = repo
        self.qdrant = qdrant
        self.embedder = embedder
        self.reranker = reranker
        self.tenant_id = tenant_id
        self.graph_linker = graph_linker

    async def retrieve(self, analysis: QueryAnalysis) -> RetrievalResult:
        query = analysis.normalized_query or analysis.original_query
        sources = analysis.source_hint or ["equipment", "operations"]
        trace = RetrievalTrace(
            query=query,
            language=analysis.language,
            intent=analysis.intent,
            sources=sources,
            index_snapshot={},
        )
        degraded = False
        per_source: list[list[Evidence]] = []
        dense_vector = self.embedder.embed([query])[0]
        indices, values = sparse_vector(query)

        for handbook in sources:
            collection = await self.repo.get_active_collection(self.tenant_id, handbook)
            if collection is None:
                degraded = True
                continue
            trace.index_snapshot[handbook] = collection
            dense_hits = await self.qdrant.search_dense(
                collection, dense_vector, limit=DEFAULT_TOP_K, tenant_id=self.tenant_id
            )
            sparse_hits = await self.qdrant.search_sparse(
                collection, indices, values, limit=DEFAULT_TOP_K, tenant_id=self.tenant_id
            )
            trace.dense_counts[handbook] = len(dense_hits)
            trace.sparse_counts[handbook] = len(sparse_hits)
            dense_ev = [_payload_to_evidence(p, s, "dense") for p, s in dense_hits]
            sparse_ev = [_payload_to_evidence(p, s, "sparse") for p, s in sparse_hits]
            per_source.append(reciprocal_rank_fusion([dense_ev, sparse_ev]))

        if not per_source:
            empty = build_context_pack([])
            trace.degraded = True
            return RetrievalResult(evidence=[], context=empty, trace=trace)

        merged = reciprocal_rank_fusion(per_source)
        trace.fused = len(merged)
        if self.graph_linker is not None and analysis.needs_graph:
            fact_evidence = await self.graph_linker.collect(analysis)
            trace.facts_used = len(fact_evidence)
            seen: set[str] = {e.evidence_id for e in merged}
            merged.extend(e for e in fact_evidence if e.evidence_id not in seen)
        merged = apply_source_quota(merged, quota=DEFAULT_QUOTA)
        reranked = self.reranker.rerank(query, merged, top_n=DEFAULT_RERANK_N)
        trace.reranked = len(reranked)
        context = build_context_pack(reranked)
        trace.selected = len(context.items)
        trace.token_count = context.token_count
        trace.degraded = degraded or context.degraded
        return RetrievalResult(evidence=reranked, context=context, trace=trace)
