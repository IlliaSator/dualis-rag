"""Text normalization for ingestion (§11.3).

Normalization is conservative: Unicode NFKC, per-line whitespace cleanup and
blank-line collapsing. Warnings, footnotes and conditions are preserved.
"""

from __future__ import annotations

import unicodedata


def normalize_text_block(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text)
    lines = [" ".join(line.split()) for line in normalized.splitlines()]
    collapsed: list[str] = []
    blank = False
    for line in lines:
        if line:
            collapsed.append(line)
            blank = False
        elif not blank:
            collapsed.append("")
            blank = True
    return "\n".join(collapsed).strip()


def strip_page_number_lines(text: str) -> str:
    """Drop standalone page-number lines (e.g. ``- 12 -`` or ``12``)."""
    result: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.isdigit():
            continue
        if stripped.startswith("-") and stripped.endswith("-") and stripped[1:-1].strip().isdigit():
            continue
        result.append(line)
    return "\n".join(result)
