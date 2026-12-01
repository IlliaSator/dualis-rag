"""Markdown parser: heading hierarchy -> sections."""

from __future__ import annotations

import re
from pathlib import Path

from dualis.contracts.documents import DocumentMetadata, Section
from dualis.ingestion.normalize import normalize_text_block, strip_page_number_lines
from dualis.ingestion.parsers.base import make_section

HEADING_RE = re.compile(r"^(#{1,4})\s+(.*\S)\s*$")


class MarkdownParser:
    """Split a Markdown document by H1-H4 headings, preserving section paths."""

    def parse(self, path: Path, metadata: DocumentMetadata, tenant_id: str) -> list[Section]:
        text = strip_page_number_lines(path.read_text(encoding="utf-8"))
        sections: list[Section] = []
        stack: list[str] = []
        buffer: list[str] = []
        ordinal = 0

        def flush() -> None:
            nonlocal ordinal, buffer
            body = normalize_text_block("\n".join(buffer))
            if body or stack:
                sections.append(
                    make_section(
                        tenant_id, metadata, list(stack) or [metadata.title], ordinal, body
                    )
                )
                ordinal += 1
            buffer = []

        for line in text.splitlines():
            match = HEADING_RE.match(line)
            if match:
                flush()
                level = len(match.group(1))
                title = match.group(2).strip()
                stack = stack[: level - 1]
                stack.append(title)
            else:
                buffer.append(line)
        flush()

        if not sections:
            sections.append(
                make_section(tenant_id, metadata, [metadata.title], 0, normalize_text_block(text))
            )
        return sections
