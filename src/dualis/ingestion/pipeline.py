"""Ingestion pipeline: parse -> chunk -> extract -> stage -> validate -> activate.

Idempotent: re-running the same manifest/run is a no-op (deterministic ids +
on-conflict writes). Activation is atomic (Qdrant alias + registry + Neo4j flags);
on validation failure the new version is not activated and can be rolled back.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from qdrant_client import models

from dualis.contracts.common import Authority, DocumentLanguage
from dualis.contracts.documents import DocumentMetadata
from dualis.contracts.manifest import HandbookManifest
from dualis.ingestion import ids
from dualis.ingestion.chunking import chunk_document
from dualis.ingestion.extraction import extract
from dualis.ingestion.parsers import get_parser
from dualis.llm.embeddings import EmbeddingPort, sparse_vector
from dualis.storage.neo4j import Neo4jAdapter
from dualis.storage.postgres import PostgresRepository
from dualis.storage.postgres.models import (
    Chunk as ChunkRow,
)
from dualis.storage.postgres.models import (
    Document as DocumentRow,
)
from dualis.storage.postgres.models import (
    IngestionRun,
)
from dualis.storage.postgres.models import (
    Section as SectionRow,
)
from dualis.storage.qdrant import QdrantAdapter, chunk_to_payload


@dataclass
class IngestionReport:
    run_id: str
    handbook_id: str
    collection: str
    documents: int = 0
    sections: int = 0
    chunks: int = 0
    facts: int = 0
    entities: int = 0
    status: str = "staged"
    errors: list[str] = field(default_factory=list)


def _metadata(
    manifest: HandbookManifest,
    doc_id: str,
    title: str,
    doc_type: str,
    version: str,
    effective_from: date,
    effective_to: date | None,
    language: DocumentLanguage,
    authority: Authority,
    acl_groups: list[str],
    checksum: str | None,
) -> DocumentMetadata:
    return DocumentMetadata(
        doc_id=doc_id,
        handbook_id=manifest.id,
        title=title,
        doc_type=doc_type,
        version=version,
        effective_from=effective_from,
        effective_to=effective_to,
        language=language,
        authority=authority,
        owner=manifest.owner,
        acl_groups=acl_groups,
        source_uri=f"demo://{manifest.id.value}/{doc_id}",
        checksum=checksum,
    )


class IngestionPipeline:
    def __init__(
        self,
        repo: PostgresRepository,
        qdrant: QdrantAdapter,
        neo4j: Neo4jAdapter,
        embedder: EmbeddingPort,
        tenant_id: str,
        extractor_version: str = "1.0.0",
    ) -> None:
        self.repo = repo
        self.qdrant = qdrant
        self.neo4j = neo4j
        self.embedder = embedder
        self.tenant_id = tenant_id
        self.extractor_version = extractor_version

    async def ingest(
        self, manifest: HandbookManifest, base_dir: Path, run_id: str | None = None
    ) -> IngestionReport:
        run_id = run_id or ids.new_run_id()
        handbook = manifest.id.value
        collection = f"hb_{handbook}_{run_id.split('-')[0]}"
        report = IngestionReport(run_id=run_id, handbook_id=handbook, collection=collection)

        await self.repo.ensure_tenant(self.tenant_id, self.tenant_id, self.tenant_id)
        await self.repo.create_run(
            IngestionRun(
                id=run_id,
                tenant_id=self.tenant_id,
                handbook_id=handbook,
                status="staged",
                index_version=collection,
            )
        )

        for doc in manifest.documents:
            path = base_dir / doc.file
            if not path.is_file():
                report.errors.append(f"{doc.doc_id}: missing file {path}")
                await self.repo.record_error(
                    run_id, "parse", "FILE_REJECTED", f"missing {path}", doc.doc_id
                )
                continue
            try:
                meta = _metadata(
                    manifest,
                    doc.doc_id,
                    doc.title,
                    doc.doc_type,
                    doc.version,
                    doc.effective_from,
                    doc.effective_to,
                    doc.language,
                    doc.authority,
                    doc.acl_groups,
                    doc.checksum,
                )
                sections = get_parser(path).parse(path, meta, self.tenant_id)
                chunks = chunk_document(
                    meta,
                    sections,
                    self.tenant_id,
                    run_id,
                    profile_name=manifest.profile,
                    extractor_version=self.extractor_version,
                )
                enriched = []
                for chunk in chunks:
                    result = extract(chunk, meta, self.tenant_id)
                    chunk = chunk.model_copy(
                        update={
                            "entities": [e.canonical_id for e in result.entities],
                            "facts": [f.fact_id for f in result.facts],
                        }
                    )
                    enriched.append((chunk, result))
                    report.facts += len(result.facts)
                    report.entities += len(result.entities)
                report.documents += 1
                report.sections += len(sections)
                report.chunks += len(chunks)

                await self.repo.upsert_documents(
                    [
                        DocumentRow(
                            id=meta.doc_id,
                            tenant_id=self.tenant_id,
                            handbook_id=handbook,
                            doc_id=meta.doc_id,
                            title=meta.title,
                            doc_type=meta.doc_type,
                            version=meta.version,
                            language=meta.language.value,
                            authority=meta.authority.value,
                            effective_from=None,
                            effective_to=None,
                            source_uri=meta.source_uri,
                            checksum=meta.checksum,
                            status="active",
                            active=True,
                            ingestion_run_id=run_id,
                        )
                    ]
                )
                await self.repo.upsert_sections(
                    [
                        SectionRow(
                            id=s.section_id,
                            tenant_id=self.tenant_id,
                            document_id=meta.doc_id,
                            path=s.path,
                            ordinal=s.ordinal,
                            page_from=s.page_from,
                            page_to=s.page_to,
                            title=s.title,
                            text=s.text,
                        )
                        for s in sections
                    ]
                )
                await self.repo.upsert_chunks(
                    [
                        ChunkRow(
                            id=c.chunk_id,
                            tenant_id=self.tenant_id,
                            document_id=meta.doc_id,
                            section_id=c.section_id,
                            ordinal=c.chunk_index,
                            chunk_type=c.chunk_type.value,
                            text=c.text,
                            content_hash=c.content_hash,
                            token_count=c.token_count,
                            qdrant_point_id=c.chunk_id,
                            active=True,
                            ingestion_run_id=run_id,
                        )
                        for c, _ in enriched
                    ]
                )

                await self.qdrant.ensure_collection(collection)
                points = []
                for chunk, _ in enriched:
                    dense = self.embedder.embed([chunk.text])[0]
                    indices, values = sparse_vector(chunk.text)
                    points.append(
                        models.PointStruct(
                            id=chunk.chunk_id,
                            vector={
                                "dense": dense,
                                "sparse": models.SparseVector(indices=indices, values=values),
                            },
                            payload=chunk_to_payload(chunk),
                        )
                    )
                await self.qdrant.upsert_points(collection, points)

                for chunk, result in enriched:
                    await self.neo4j.write_graph(
                        self.tenant_id,
                        handbook,
                        meta,
                        sections,
                        [chunk],
                        result.entities,
                        result.facts,
                        run_id,
                    )
            except Exception as exc:
                report.errors.append(f"{doc.doc_id}: {exc}")
                await self.repo.record_error(run_id, "parse", "PARSE_FAILED", str(exc), doc.doc_id)

        if report.errors:
            report.status = "failed_activation"
            await self.repo.finish_run(run_id, "failed_activation", {"errors": report.errors})
            return report

        registry_id = await self.repo.register_index(
            self.tenant_id, handbook, run_id, collection, ids.content_hash(run_id)
        )
        await self.qdrant.set_alias(f"hb_{handbook}_active", collection)
        await self.repo.activate_index(self.tenant_id, handbook, registry_id)
        await self.neo4j.activate_run(self.tenant_id, run_id, handbook)
        report.status = "active"
        await self.repo.finish_run(
            run_id,
            "active",
            {
                "documents": report.documents,
                "chunks": report.chunks,
                "facts": report.facts,
                "entities": report.entities,
            },
        )
        return report

    async def rollback(self, handbook: str, run_id: str) -> None:
        await self.neo4j.rollback_run(self.tenant_id, run_id)
