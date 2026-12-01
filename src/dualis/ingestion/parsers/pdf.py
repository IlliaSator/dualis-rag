"""PDF parser: one section per page via pypdf text layer.

Scanned PDFs with no text layer yield an empty document, which the pipeline
quarantines (never silently indexed).
"""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader

from dualis.contracts.documents import DocumentMetadata, Section
from dualis.ingestion.normalize import normalize_text_block
from dualis.ingestion.parsers.base import make_section


class PdfParser:
    def parse(self, path: Path, metadata: DocumentMetadata, tenant_id: str) -> list[Section]:
        reader = PdfReader(str(path))
        sections: list[Section] = []
        for index, page in enumerate(reader.pages):
            text = normalize_text_block(page.extract_text() or "")
            sections.append(
                make_section(
                    tenant_id,
                    metadata,
                    [metadata.title, f"Page {index + 1}"],
                    index,
                    text,
                    page_from=index + 1,
                    page_to=index + 1,
                )
            )
        return sections
