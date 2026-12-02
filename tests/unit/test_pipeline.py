"""Unit tests for the ingestion pipeline orchestration (in-memory fakes)."""

from __future__ import annotations

from pathlib import Path

import yaml

from dualis.contracts.manifest import HandbookManifest
from dualis.ingestion.pipeline import IngestionPipeline
from dualis.llm.embeddings import HashingEmbedder

MANIFEST = {
    "id": "equipment",
    "title": "Equipment",
    "authority": "primary",
    "owner": "Engineering",
    "default_acl": ["demo-users"],
    "language": "en",
    "profile": "equipment_profile",
    "source": {"type": "local", "path": "."},
    "documents": [
        {
            "doc_id": "eq-m-017",
            "file": "eq-m-017.md",
            "title": "Pump N-204 Manual",
            "doc_type": "manual",
            "version": "3.2",
            "effective_from": "2025-03-01",
            "language": "en",
            "authority": "primary",
            "acl_groups": ["demo-users"],
        }
    ],
}

DOC = (
    "# 4 Operation\nPump N-204. Fault F-204 indicates vibration.\n"
    "## 4.2 Maintenance\nInspect every 250 hours.\n"
    "| Parameter | Value | Unit |\n| --- | --- | --- |\n| max_temp | 500 | degC |\n"
    "1. Lock out the pump.\n2. Replace the seal.\nRole: mechanic.\n"
)


class FakeRepo:
    def __init__(self) -> None:
        self.chunk_ids: list[str] = []
        self.activated: list[int] = []
        self.finished: list[str] = []

    async def create_run(self, run: object) -> None:
        pass

    async def ensure_tenant(self, tenant_id: str, slug: str, name: str) -> None:
        pass

    async def upsert_documents(self, documents: list[object]) -> int:
        return len(documents)

    async def upsert_sections(self, sections: list[object]) -> int:
        return len(sections)

    async def upsert_chunks(self, chunks: list[object]) -> int:
        self.chunk_ids.extend(c.id for c in chunks)
        return len(chunks)

    async def record_error(self, *args: object, **kwargs: object) -> None:
        pass

    async def register_index(self, *args: object, **kwargs: object) -> int:
        return 1

    async def activate_index(self, tenant: str, handbook: str, registry_id: int) -> None:
        self.activated.append(registry_id)

    async def finish_run(self, run_id: str, status: str, stats: dict) -> None:
        self.finished.append(status)


class FakeQdrant:
    def __init__(self) -> None:
        self.point_ids: list[str] = []
        self.alias: str | None = None

    async def ensure_collection(self, name: str) -> None:
        pass

    async def upsert_points(self, name: str, points: list[object]) -> None:
        self.point_ids.extend(p.id for p in points)

    async def set_alias(self, alias: str, collection: str) -> None:
        self.alias = alias


class FakeNeo4j:
    def __init__(self) -> None:
        self.activated: list[str] = []

    async def write_graph(self, *args: object, **kwargs: object) -> None:
        pass

    async def activate_run(self, tenant: str, run_id: str, handbook: str | None = None) -> None:
        self.activated.append(run_id)

    async def rollback_run(self, tenant: str, run_id: str) -> None:
        pass


def _pipeline(
    tmp_path: Path,
) -> tuple[IngestionPipeline, FakeRepo, FakeQdrant, FakeNeo4j, HandbookManifest]:
    (tmp_path / "eq-m-017.md").write_text(DOC, encoding="utf-8")
    manifest_path = tmp_path / "manifest.yaml"
    manifest_path.write_text(yaml.safe_dump(MANIFEST), encoding="utf-8")
    manifest = HandbookManifest.model_validate(MANIFEST)
    repo, qdrant, neo4j = FakeRepo(), FakeQdrant(), FakeNeo4j()
    pipeline = IngestionPipeline(repo, qdrant, neo4j, HashingEmbedder(), "demo")  # type: ignore[arg-type]
    return pipeline, repo, qdrant, neo4j, manifest


async def test_pipeline_ingest_and_idempotent(tmp_path: Path) -> None:
    pipeline, repo, qdrant, neo4j, manifest = _pipeline(tmp_path)
    run_id = "run-fixed-0001"
    first = await pipeline.ingest(manifest, tmp_path, run_id=run_id)
    assert first.status == "active"
    assert first.documents == 1
    assert first.chunks > 0
    assert first.facts > 0
    assert qdrant.alias == "hb_equipment_active"
    assert neo4j.activated == [run_id]
    first_ids = list(repo.chunk_ids)

    second = await pipeline.ingest(manifest, tmp_path, run_id=run_id)
    assert second.status == "active"
    # Deterministic ids -> same chunk ids, no duplicates.
    assert repo.chunk_ids[: len(first_ids)] == first_ids
    assert len(set(repo.chunk_ids)) == len(first_ids)


async def test_pipeline_quarantines_on_error(tmp_path: Path) -> None:
    pipeline, _repo, qdrant, neo4j, manifest = _pipeline(tmp_path)
    # Remove the document file so parsing fails.
    (tmp_path / "eq-m-017.md").unlink()
    report = await pipeline.ingest(manifest, tmp_path, run_id="run-bad-0001")
    assert report.status == "failed_activation"
    assert report.errors
    assert qdrant.alias is None
    assert not neo4j.activated
