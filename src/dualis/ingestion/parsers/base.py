"""Parser protocol and shared helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from dualis.contracts.documents import DocumentMetadata, Section
from dualis.ingestion import ids


@runtime_checkable
class Parser(Protocol):
    """Parse a source file into sections."""

    def parse(self, path: Path, metadata: DocumentMetadata, tenant_id: str) -> list[Section]: ...


def make_section(
    tenant_id: str,
    metadata: DocumentMetadata,
    path: list[str],
    ordinal: int,
    text: str,
    page_from: int | None = None,
    page_to: int | None = None,
) -> Section:
    path_str = "/".join(path)
    sid = ids.section_id(
        tenant_id, metadata.handbook_id.value, metadata.doc_id, metadata.version, path_str
    )
    title = path[-1] if path else metadata.title
    return Section(
        section_id=sid,
        doc_id=metadata.doc_id,
        title=title,
        path=path,
        ordinal=ordinal,
        page_from=page_from,
        page_to=page_to,
        text=text,
    )


def get_parser(path: Path) -> Parser:
    suffix = path.suffix.lower()
    if suffix == ".md":
        from dualis.ingestion.parsers.markdown import MarkdownParser

        return MarkdownParser()
    if suffix == ".csv":
        from dualis.ingestion.parsers.csv import CsvParser

        return CsvParser()
    if suffix == ".pdf":
        from dualis.ingestion.parsers.pdf import PdfParser

        return PdfParser()
    raise ValueError(f"unsupported file type: {suffix}")
