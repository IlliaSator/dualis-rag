"""Build OrchestratorDeps from settings (production wiring)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from dualis.config.settings import Settings
from dualis.contracts.common import FactType, HandbookId
from dualis.contracts.facts import Fact
from dualis.contracts.query import QueryAnalysis
from dualis.crag import CragPipeline
from dualis.graph import GraphLinker
from dualis.llm.embeddings import BgeM3Embedder, EmbeddingPort, HashingEmbedder
from dualis.llm.provider import ChatPort, OpenAICompatClient
from dualis.orchestrator.deps import OrchestratorDeps
from dualis.retrieval.analysis import QueryAnalyzer
from dualis.retrieval.rerank import MMRReranker
from dualis.retrieval.retriever import RetrievalPipeline
from dualis.storage.neo4j import Neo4jAdapter
from dualis.storage.postgres import PostgresRepository
from dualis.storage.qdrant import QdrantAdapter


def _to_fact(row: dict[str, Any], tenant: str) -> Fact:
    return Fact(
        fact_id=row["id"],
        tenant_id=tenant,
        handbook_id=HandbookId(row["handbook_id"]),
        fact_type=FactType(row["fact_type"]),
        subject_id=row.get("subject_id") or "",
        predicate=row["predicate"],
        value_text=row["value_text"] or "",
        value_number=row["value_number"],
        unit=row["unit"],
        unit_normalized=row["unit"],
        value_normalized=row["value_number"],
        conditions="",
        confidence=row["confidence"] or 0.0,
        extractor_version="1.0.0",
        source_chunk_id=row["chunk_id"] or "",
    )


async def build_deps(settings: Settings, session: AsyncSession) -> OrchestratorDeps:
    repo = PostgresRepository(session)
    qdrant = QdrantAdapter(settings.qdrant_url)
    neo4j = Neo4jAdapter(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)

    has_llm = bool(settings.llm_api_key)
    if has_llm:
        embedder: EmbeddingPort = BgeM3Embedder(
            settings.llm_base_url, settings.embedding_model, settings.llm_api_key
        )
        chat: ChatPort | None = OpenAICompatClient(
            settings.llm_base_url, settings.llm_api_key, settings.llm_model
        )
    else:
        embedder = HashingEmbedder()
        chat = None

    retriever = RetrievalPipeline(
        repo,
        qdrant,
        embedder,
        MMRReranker(embedder=embedder),
        settings.tenant_id,
        graph_linker=GraphLinker(neo4j, repo, settings.tenant_id),
    )

    async def facts_fn(analysis: QueryAnalysis) -> list[Fact]:
        ids = [e.canonical_id for e in analysis.entities if e.canonical_id]
        if not ids:
            return []
        rows = await neo4j.find_facts(settings.tenant_id, ids)
        facts = [_to_fact(r, settings.tenant_id) for r in rows]
        # For conflict-checking intents, also pull cross-handbook facts by
        # predicate and re-subject them to the query entity so conflicts surface.
        if analysis.needs_conflict_check:
            subject = ids[0]
            seen = {f.fact_id for f in facts}
            for predicate in ("maintenance_interval", "max_temp", "max_pressure"):
                for r in await neo4j.find_facts_by_predicate(settings.tenant_id, predicate):
                    fact = _to_fact(r, settings.tenant_id)
                    if fact.fact_id in seen:
                        continue
                    fact.subject_id = subject
                    facts.append(fact)
                    seen.add(fact.fact_id)
        return facts

    return OrchestratorDeps(
        analyzer=QueryAnalyzer(),
        retriever=retriever,
        crag=CragPipeline(),
        tenant_id=settings.tenant_id,
        facts_fn=facts_fn,
        repo=repo,
        chat=chat,
    )
