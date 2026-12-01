"""CSV parser: rows -> a Markdown table section (headers preserved)."""

from __future__ import annotations

import csv
from pathlib import Path

from dualis.contracts.documents import DocumentMetadata, Section
from dualis.ingestion.parsers.base import make_section


class CsvParser:
    """Serialize a CSV into a single Markdown table section."""

    def parse(self, path: Path, metadata: DocumentMetadata, tenant_id: str) -> list[Section]:
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.reader(handle))
        if not rows:
            return [make_section(tenant_id, metadata, [metadata.title], 0, "")]
        header = rows[0]
        lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
        for row in rows[1:]:
            padded = row + [""] * (len(header) - len(row))
            lines.append("| " + " | ".join(padded[: len(header)]) + " |")
        return [make_section(tenant_id, metadata, [metadata.title], 0, "\n".join(lines))]
