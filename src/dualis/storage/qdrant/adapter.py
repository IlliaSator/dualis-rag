"""Qdrant adapter: dense + sparse collections, payload indexes, aliases."""

from __future__ import annotations

from typing import Any

from qdrant_client import AsyncQdrantClient, models

from dualis.contracts.documents import Chunk

DENSE_VECTOR = "dense"
SPARSE_VECTOR = "sparse"
DEFAULT_DENSE_SIZE = 1024

PAYLOAD_FIELDS: tuple[tuple[str, models.PayloadSchemaType], ...] = (
    ("tenant_id", models.PayloadSchemaType.KEYWORD),
    ("handbook_id", models.PayloadSchemaType.KEYWORD),
    ("doc_id", models.PayloadSchemaType.KEYWORD),
    ("doc_type", models.PayloadSchemaType.KEYWORD),
    ("language", models.PayloadSchemaType.KEYWORD),
    ("authority", models.PayloadSchemaType.KEYWORD),
    ("status", models.PayloadSchemaType.KEYWORD),
    ("effective_from", models.PayloadSchemaType.DATETIME),
    ("effective_to", models.PayloadSchemaType.DATETIME),
    ("section_path", models.PayloadSchemaType.KEYWORD),
    ("acl_groups", models.PayloadSchemaType.KEYWORD),
    ("ingestion_run_id", models.PayloadSchemaType.KEYWORD),
    ("chunk_type", models.PayloadSchemaType.KEYWORD),
)


def chunk_to_payload(chunk: Chunk) -> dict[str, Any]:
    """Map a Chunk contract to a Qdrant payload (search copy, not source of truth)."""
    return {
        "tenant_id": chunk.tenant_id,
        "handbook_id": chunk.handbook_id.value,
        "doc_id": chunk.doc_id,
        "doc_title": chunk.doc_title,
        "doc_type": chunk.doc_type,
        "doc_version": chunk.doc_version,
        "section_id": chunk.section_id,
        "section_path": chunk.section_path,
        "chunk_id": chunk.chunk_id,
        "parent_id": chunk.parent_id,
        "chunk_index": chunk.chunk_index,
        "chunk_type": chunk.chunk_type.value,
        "page_from": chunk.page_from,
        "page_to": chunk.page_to,
        "table_id": chunk.table_id,
        "language": chunk.language.value,
        "authority": chunk.authority.value,
        "effective_from": chunk.effective_from.isoformat(),
        "effective_to": chunk.effective_to.isoformat() if chunk.effective_to else None,
        "status": chunk.status.value,
        "acl_groups": chunk.acl_groups,
        "source_uri": chunk.source_uri,
        "content_hash": chunk.content_hash,
        "ingestion_run_id": chunk.ingestion_run_id,
        "extractor_version": chunk.extractor_version,
        "entities": chunk.entities,
        "facts": chunk.facts,
        "text": chunk.text,
        "parent_text": chunk.parent_text,
        "quality_flags": chunk.quality_flags,
    }


class QdrantAdapter:
    """Thin async wrapper over Qdrant with version-alias support."""

    def __init__(self, url: str, dense_size: int = DEFAULT_DENSE_SIZE) -> None:
        self.client = AsyncQdrantClient(url=url, check_compatibility=False)
        self.dense_size = dense_size

    async def close(self) -> None:
        await self.client.close()

    async def collection_exists(self, name: str) -> bool:
        return await self.client.collection_exists(name)

    async def ensure_collection(self, name: str) -> None:
        if await self.collection_exists(name):
            return
        await self.client.create_collection(
            collection_name=name,
            vectors_config={
                DENSE_VECTOR: models.VectorParams(
                    size=self.dense_size,
                    distance=models.Distance.COSINE,
                    hnsw_config=models.HnswConfigDiff(m=16, ef_construct=128),
                )
            },
            sparse_vectors_config={
                SPARSE_VECTOR: models.SparseVectorParams(
                    index=models.SparseIndexParams(on_disk=True)
                )
            },
        )
        for field, schema in PAYLOAD_FIELDS:
            await self.client.create_payload_index(
                collection_name=name, field_name=field, field_schema=schema
            )

    async def upsert_points(self, name: str, points: list[models.PointStruct]) -> None:
        if not points:
            return
        await self.client.upsert(collection_name=name, points=points, wait=True)

    async def count(self, name: str) -> int:
        result = await self.client.count(collection_name=name, exact=True)
        return int(result.count)

    async def set_alias(self, alias: str, collection: str) -> None:
        await self.client.update_collection_aliases(
            change_aliases_operations=[
                models.DeleteAliasOperation(delete_alias=models.DeleteAlias(alias_name=alias)),
                models.CreateAliasOperation(
                    create_alias=models.CreateAlias(alias_name=alias, collection_name=collection)
                ),
            ]
        )

    async def delete_collection(self, name: str) -> None:
        if await self.collection_exists(name):
            await self.client.delete_collection(collection_name=name)

    async def search_dense(
        self,
        collection: str,
        vector: list[float],
        limit: int = 40,
        tenant_id: str | None = None,
    ) -> list[tuple[dict[str, Any], float]]:
        query_filter = None
        if tenant_id is not None:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(key="tenant_id", match=models.MatchValue(value=tenant_id))
                ]
            )
        result = await self.client.query_points(
            collection_name=collection,
            query=vector,
            using=DENSE_VECTOR,
            limit=limit,
            query_filter=query_filter,
            with_payload=True,
        )
        return [(dict(p.payload or {}), float(p.score)) for p in result.points]

    async def search_sparse(
        self,
        collection: str,
        indices: list[int],
        values: list[float],
        limit: int = 40,
        tenant_id: str | None = None,
    ) -> list[tuple[dict[str, Any], float]]:
        query_filter = None
        if tenant_id is not None:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(key="tenant_id", match=models.MatchValue(value=tenant_id))
                ]
            )
        result = await self.client.query_points(
            collection_name=collection,
            query=models.SparseVector(indices=indices, values=values),
            using=SPARSE_VECTOR,
            limit=limit,
            query_filter=query_filter,
            with_payload=True,
        )
        return [(dict(p.payload or {}), float(p.score)) for p in result.points]
