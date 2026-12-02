"""Integration test for the query API against the live stack.

Skips when services are unreachable. Uses the default deps provider (tenant=demo),
which must already have the demo corpus ingested (``dualis ingest``).
"""

from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient
from neo4j import AsyncGraphDatabase
from qdrant_client import AsyncQdrantClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from dualis.api.app import create_app
from dualis.config.settings import get_settings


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


@pytest.fixture(scope="module")
def client() -> TestClient:
    # One client (one event loop) so the cached engine is not bound to a closed loop.
    return TestClient(create_app())


def test_query_endpoint_returns_citations(client: TestClient) -> None:
    resp = client.post("/query", json={"query": "max temperature N-204"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"]
    assert body["citations"]
    assert body["decision"]["action"] in {"answer", "refine", "reframe"}
