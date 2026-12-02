"""Live CrewAI deep-investigation test (requires crewai + services).

Skipped when crewai (stack extra) or the stack is unreachable. Exercises the real
CrewAIRunner end-to-end with read-only tools and the fallback-safe investigator.
"""

from __future__ import annotations

import asyncio

import pytest
from neo4j import AsyncGraphDatabase
from qdrant_client import AsyncQdrantClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from dualis.config.settings import get_settings
from dualis.contracts.query import EntityMention, QueryAnalysis, QueryConstraints
from dualis.crew import CrewAIRunner, CrewConfig, DeepInvestigator
from dualis.graph import GraphLinker
from dualis.llm.embeddings import HashingEmbedder
from dualis.retrieval.rerank import MMRReranker
from dualis.retrieval.retriever import RetrievalPipeline
from dualis.storage.neo4j import Neo4jAdapter
from dualis.storage.postgres import PostgresRepository, make_sessionmaker
from dualis.storage.qdrant import QdrantAdapter

pytest.importorskip("crewai")


def _services_available() -> bool:
    async def _check() -> bool:
        s = get_settings()
        try:
            pg = create_async_engine(s.database_url)
            async with pg.connect() as conn:
                await conn.execute(text("SELECT 1"))
            await pg.dispose()
            q = AsyncQdrantClient(url=s.qdrant_url, check_compatibility=False)
            await q.collection_exists("__probe__")
            await q.close()
            n = AsyncGraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))
            await n.verify_connectivity()
            await n.close()
            return True
        except Exception:
            return False

    return asyncio.run(_check())


pytestmark = pytest.mark.skipif(not _services_available(), reason="stack not reachable")


async def test_deep_investigator_runs_or_falls_back() -> None:
    s = get_settings()
    engine = create_async_engine(s.database_url)
    sessionmaker = make_sessionmaker(engine)
    qdrant = QdrantAdapter(s.qdrant_url)
    neo4j = Neo4jAdapter(s.neo4j_uri, s.neo4j_user, s.neo4j_password)
    embedder = HashingEmbedder()
    async with sessionmaker() as session:
        repo = PostgresRepository(session)
        retriever = RetrievalPipeline(
            repo,
            qdrant,
            embedder,
            MMRReranker(embedder=embedder),
            s.tenant_id,
            graph_linker=GraphLinker(neo4j, repo, s.tenant_id),
        )
        runner = CrewAIRunner(CrewConfig(), agents=[], tasks=[])
        investigator = DeepInvestigator(runner, retriever, neo4j, s.tenant_id)
        analysis = QueryAnalysis(
            original_query="interval N-204",
            normalized_query="interval n-204",
            language="en",
            response_language="en",
            intent="cross_handbook",
            complexity="complex",
            source_hint=["equipment", "operations"],
            entities=[
                EntityMention(text="N-204", canonical_id="n-204", type="equipment", confidence=0.9)
            ],
            constraints=QueryConstraints(),
        )
        result = await investigator.run(analysis)
        # Either a validated report or a clean fallback — never a fabricated answer.
        assert result.crew_fallback or result.report is not None
    await qdrant.close()
    await neo4j.close()
    await engine.dispose()
