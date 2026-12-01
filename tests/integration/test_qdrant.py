"""Integration tests for the Qdrant adapter (requires a running Qdrant).

Skipped automatically when Qdrant is unreachable.
"""

from __future__ import annotations

import asyncio
import uuid

import pytest
from qdrant_client import AsyncQdrantClient, models

from dualis.config.settings import get_settings
from dualis.storage.qdrant import QdrantAdapter


def _qdrant_available() -> bool:
    async def _check() -> bool:
        client = AsyncQdrantClient(url=get_settings().qdrant_url)
        try:
            await client.collection_exists("__probe__")
            return True
        except Exception:
            return False
        finally:
            await client.close()

    return asyncio.run(_check())


pytestmark = pytest.mark.skipif(not _qdrant_available(), reason="Qdrant not reachable")


def _point(point_id: str) -> models.PointStruct:
    dense = [0.01 * (i % 7) for i in range(1024)]
    return models.PointStruct(
        id=point_id,
        vector={
            "dense": dense,
            "sparse": models.SparseVector(indices=[1, 5, 9], values=[0.3, 0.2, 0.1]),
        },
        payload={"tenant_id": "demo", "handbook_id": "equipment", "chunk_id": point_id},
    )


async def test_collection_alias_and_idempotent_upsert() -> None:
    adapter = QdrantAdapter(get_settings().qdrant_url)
    run = uuid.uuid4().hex[:8]
    collection = f"hb_equipment_test_{run}"
    alias = f"hb_equipment_test_alias_{run}"
    try:
        await adapter.ensure_collection(collection)
        assert await adapter.collection_exists(collection)
        point = _point("11111111-1111-5111-8111-111111111111")
        await adapter.upsert_points(collection, [point])
        await adapter.upsert_points(collection, [point])  # idempotent
        assert await adapter.count(collection) == 1
        await adapter.set_alias(alias, collection)
        await adapter.delete_collection(collection)
        assert not await adapter.collection_exists(collection)
    finally:
        await adapter.close()
