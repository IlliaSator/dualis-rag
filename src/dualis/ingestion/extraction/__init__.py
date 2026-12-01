"""Extraction package."""

from __future__ import annotations

from dualis.ingestion.extraction.extractor import (
    ExtractionResult,
    extract,
    extract_entities,
    extract_facts,
)

__all__ = ["ExtractionResult", "extract", "extract_entities", "extract_facts"]
