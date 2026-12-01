"""Parsers: Markdown, CSV, PDF. DOCX/HTML/XLSX are deferred to v1.0.0."""

from __future__ import annotations

from dualis.ingestion.parsers.base import Parser, get_parser, make_section
from dualis.ingestion.parsers.csv import CsvParser
from dualis.ingestion.parsers.markdown import MarkdownParser
from dualis.ingestion.parsers.pdf import PdfParser

__all__ = [
    "CsvParser",
    "MarkdownParser",
    "Parser",
    "PdfParser",
    "get_parser",
    "make_section",
]
