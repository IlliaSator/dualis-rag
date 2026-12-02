"""PostgreSQL repositories with mandatory tenant scoping and idempotent writes."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from dualis.storage.postgres.models import (
    Base,
    Chunk,
    Document,
    Handbook,
    IndexRegistry,
    IngestionError,
    IngestionRun,
    Section,
    Tenant,
)


async def create_schema(engine: AsyncEngine) -> None:
    """Create all tables (used by tests and bootstrap; Alembic for production)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


class PostgresRepository:
    """Repository over a single tenant-scoped session."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def ensure_tenant(self, tenant_id: str, slug: str, name: str) -> None:
        await self.session.execute(
            pg_insert(Tenant)
            .values(id=tenant_id, slug=slug, name=name, settings_json={})
            .on_conflict_do_nothing(index_elements=[Tenant.id])
        )

    async def upsert_handbook(self, handbook: Handbook) -> None:
        await self.session.execute(
            pg_insert(Handbook)
            .values(
                id=handbook.id,
                tenant_id=handbook.tenant_id,
                code=handbook.code,
                title=handbook.title,
                authority=handbook.authority,
                active_run_id=handbook.active_run_id,
            )
            .on_conflict_do_update(
                index_elements=[Handbook.id],
                set_={"title": handbook.title, "authority": handbook.authority},
            )
        )

    async def upsert_documents(self, documents: list[Document]) -> int:
        if not documents:
            return 0
        rows = [
            {
                "id": d.id,
                "tenant_id": d.tenant_id,
                "handbook_id": d.handbook_id,
                "doc_id": d.doc_id,
                "title": d.title,
                "doc_type": d.doc_type,
                "version": d.version,
                "language": d.language,
                "authority": d.authority,
                "effective_from": d.effective_from,
                "effective_to": d.effective_to,
                "source_uri": d.source_uri,
                "checksum": d.checksum,
                "status": d.status,
                "active": d.active,
                "ingestion_run_id": d.ingestion_run_id,
            }
            for d in documents
        ]
        await self.session.execute(
            pg_insert(Document).values(rows).on_conflict_do_nothing(index_elements=[Document.id])
        )
        return len(rows)

    async def upsert_sections(self, sections: list[Section]) -> int:
        if not sections:
            return 0
        rows = [
            {
                "id": s.id,
                "tenant_id": s.tenant_id,
                "document_id": s.document_id,
                "path": s.path,
                "ordinal": s.ordinal,
                "page_from": s.page_from,
                "page_to": s.page_to,
                "title": s.title,
                "text": s.text,
            }
            for s in sections
        ]
        await self.session.execute(
            pg_insert(Section).values(rows).on_conflict_do_nothing(index_elements=[Section.id])
        )
        return len(rows)

    async def upsert_chunks(self, chunks: list[Chunk]) -> int:
        """Idempotent insert; re-ingesting the same chunk_id is a no-op."""
        if not chunks:
            return 0
        rows = [
            {
                "id": c.id,
                "tenant_id": c.tenant_id,
                "document_id": c.document_id,
                "section_id": c.section_id,
                "ordinal": c.ordinal,
                "chunk_type": c.chunk_type,
                "text": c.text,
                "content_hash": c.content_hash,
                "token_count": c.token_count,
                "qdrant_point_id": c.qdrant_point_id,
                "active": c.active,
                "ingestion_run_id": c.ingestion_run_id,
            }
            for c in chunks
        ]
        await self.session.execute(
            pg_insert(Chunk).values(rows).on_conflict_do_nothing(index_elements=[Chunk.id])
        )
        return len(rows)

    async def get_chunks_by_ids(self, tenant_id: str, ids: list[str]) -> dict[str, Chunk]:
        if not ids:
            return {}
        result = await self.session.execute(
            select(Chunk).where(Chunk.tenant_id == tenant_id, Chunk.id.in_(ids))
        )
        return {c.id: c for c in result.scalars()}

    async def count_chunks(self, tenant_id: str, handbook_id: str | None = None) -> int:
        stmt = select(func.count()).select_from(Chunk).where(Chunk.tenant_id == tenant_id)
        if handbook_id is not None:
            stmt = stmt.join(Document, Document.id == Chunk.document_id).where(
                Document.handbook_id == handbook_id
            )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def create_run(self, run: IngestionRun) -> None:
        await self.session.execute(
            pg_insert(IngestionRun)
            .values(
                id=run.id,
                tenant_id=run.tenant_id,
                handbook_id=run.handbook_id,
                status=run.status,
                index_version=run.index_version,
                stats_json=run.stats_json,
                error_json=run.error_json,
                git_sha=run.git_sha,
                config_hash=run.config_hash,
                started_at=run.started_at or datetime.now(UTC),
            )
            .on_conflict_do_nothing(index_elements=[IngestionRun.id])
        )

    async def finish_run(self, run_id: str, status: str, stats: dict[str, object]) -> None:
        run = await self.session.get(IngestionRun, run_id)
        if run is None:
            return
        run.status = status
        run.stats_json = stats
        run.finished_at = datetime.now(UTC)

    async def record_error(
        self, run_id: str, stage: str, code: str, message: str, doc_id: str | None = None
    ) -> None:
        self.session.add(
            IngestionError(run_id=run_id, doc_id=doc_id, stage=stage, code=code, message=message)
        )

    async def register_index(
        self, tenant_id: str, handbook_id: str, run_id: str, collection: str, checksum: str
    ) -> int:
        result = await self.session.execute(
            pg_insert(IndexRegistry)
            .values(
                tenant_id=tenant_id,
                handbook_id=handbook_id,
                run_id=run_id,
                qdrant_collection=collection,
                status="staged",
                checksum=checksum,
                stats_json={},
            )
            .returning(IndexRegistry.id)
        )
        return int(result.scalar_one())

    async def activate_index(self, tenant_id: str, handbook_id: str, registry_id: int) -> None:
        """Atomically activate a registry row and deactivate the previous one."""
        row = await self.session.get(IndexRegistry, registry_id)
        if row is None:
            raise ValueError(f"index_registry row {registry_id} not found")
        previous = await self.session.execute(
            select(IndexRegistry).where(
                IndexRegistry.tenant_id == tenant_id,
                IndexRegistry.handbook_id == handbook_id,
                IndexRegistry.status == "active",
            )
        )
        for old in previous.scalars():
            old.status = "superseded"
        row.status = "active"
        row.activated_at = datetime.now(UTC)
        handbook = await self.session.execute(
            select(Handbook).where(Handbook.tenant_id == tenant_id, Handbook.code == handbook_id)
        )
        hb = handbook.scalar_one_or_none()
        if hb is not None:
            hb.active_run_id = row.run_id

    async def get_active_collection(self, tenant_id: str, handbook_id: str) -> str | None:
        result = await self.session.execute(
            select(IndexRegistry.qdrant_collection).where(
                IndexRegistry.tenant_id == tenant_id,
                IndexRegistry.handbook_id == handbook_id,
                IndexRegistry.status == "active",
            )
        )
        return result.scalar_one_or_none()
