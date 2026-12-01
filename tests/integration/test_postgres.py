"""Integration tests for the PostgreSQL repository (requires a running Postgres).

Skipped automatically when the database is unreachable (e.g. base CI job).
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from dualis.config.settings import get_settings
from dualis.storage.postgres import (
    PostgresRepository,
    create_schema,
    make_sessionmaker,
)
from dualis.storage.postgres.models import Chunk, Document, Handbook


def _db_available() -> bool:
    import asyncio

    async def _check() -> bool:
        engine = create_async_engine(get_settings().database_url)
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception:
            return False
        finally:
            await engine.dispose()

    return asyncio.run(_check())


pytestmark = pytest.mark.skipif(not _db_available(), reason="Postgres not reachable")


async def test_chunk_upsert_is_idempotent() -> None:
    settings = get_settings()
    engine = create_async_engine(settings.database_url)
    await create_schema(engine)
    sessionmaker = make_sessionmaker(engine)
    tenant = f"test-{uuid.uuid4().hex[:8]}"
    run_id = f"run-{uuid.uuid4().hex[:8]}"
    try:
        async with sessionmaker() as session:
            repo = PostgresRepository(session)
            await repo.ensure_tenant(tenant, tenant, tenant)
            await repo.upsert_handbook(
                Handbook(
                    id=f"{tenant}-equipment",
                    tenant_id=tenant,
                    code="equipment",
                    title="Equipment",
                    authority="primary",
                    active_run_id=None,
                )
            )
            await repo.upsert_documents(
                [
                    Document(
                        id=f"{tenant}-doc",
                        tenant_id=tenant,
                        handbook_id="equipment",
                        doc_id="eq-m-017",
                        title="Pump",
                        doc_type="manual",
                        version="3.2",
                        language="en",
                        authority="primary",
                        effective_from=None,
                        effective_to=None,
                        source_uri="demo://equipment/eq-m-017",
                        checksum="sha256:x",
                        status="active",
                        active=True,
                        ingestion_run_id=run_id,
                    )
                ]
            )
            chunk = Chunk(
                id=f"{tenant}-chunk",
                tenant_id=tenant,
                document_id=f"{tenant}-doc",
                section_id=f"{tenant}-sec",
                ordinal=0,
                chunk_type="text",
                text="hello",
                content_hash="sha256:x",
                token_count=1,
                qdrant_point_id=f"{tenant}-chunk",
                active=True,
                ingestion_run_id=run_id,
            )
            first = await repo.upsert_chunks([chunk])
            second = await repo.upsert_chunks([chunk])
            await session.commit()
            assert first == 1
            assert second == 1  # reported as attempted, but no duplicate row
            count = await repo.count_chunks(tenant)
            assert count == 1

            reg_id = await repo.register_index(
                tenant, "equipment", run_id, f"hb_equipment_{run_id}", "sha256:x"
            )
            await repo.activate_index(tenant, "equipment", reg_id)
            await session.commit()
            active = await repo.get_active_collection(tenant, "equipment")
            assert active == f"hb_equipment_{run_id}"
    finally:
        async with sessionmaker() as session:
            await session.execute(text("DELETE FROM chunks WHERE tenant_id = :t"), {"t": tenant})
            await session.execute(text("DELETE FROM documents WHERE tenant_id = :t"), {"t": tenant})
            await session.execute(
                text("DELETE FROM index_registry WHERE tenant_id = :t"), {"t": tenant}
            )
            await session.execute(
                text("DELETE FROM ingestion_runs WHERE tenant_id = :t"), {"t": tenant}
            )
            await session.execute(text("DELETE FROM handbooks WHERE tenant_id = :t"), {"t": tenant})
            await session.execute(text("DELETE FROM tenants WHERE id = :t"), {"t": tenant})
            await session.commit()
        await engine.dispose()
