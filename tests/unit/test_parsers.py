"""Unit tests for the ingestion parsers."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from dualis.contracts.common import Authority, DocumentLanguage, HandbookId
from dualis.contracts.documents import DocumentMetadata
from dualis.ingestion.parsers import get_parser
from dualis.ingestion.parsers.csv import CsvParser
from dualis.ingestion.parsers.markdown import MarkdownParser
from dualis.ingestion.parsers.pdf import PdfParser

FIXTURES = Path(__file__).parent.parent / "fixtures"


def _meta(doc_id: str = "eq-m-017") -> DocumentMetadata:
    return DocumentMetadata(
        doc_id=doc_id,
        handbook_id=HandbookId.equipment,
        title="Pump Manual",
        doc_type="manual",
        version="3.2",
        effective_from=date(2025, 3, 1),
        language=DocumentLanguage.en,
        authority=Authority.primary,
        owner="Engineering",
        acl_groups=["demo-users"],
        source_uri=f"demo://equipment/{doc_id}",
    )


def test_markdown_sections_preserve_hierarchy(tmp_path: Path) -> None:
    md = tmp_path / "doc.md"
    md.write_text(
        "# 1 Operation\nintro text\n## 1.2 Vibration\nvibration text\n### 1.2.1 Limits\nlimit text\n",
        encoding="utf-8",
    )
    sections = MarkdownParser().parse(md, _meta(), "demo")
    paths = [s.path for s in sections]
    assert ["1 Operation"] in paths
    assert ["1 Operation", "1.2 Vibration"] in paths
    assert ["1 Operation", "1.2 Vibration", "1.2.1 Limits"] in paths
    assert all(s.section_id for s in sections)


def test_csv_becomes_table_with_headers(tmp_path: Path) -> None:
    csv_file = tmp_path / "params.csv"
    csv_file.write_text("parameter,value,unit\nmax_temp,500,degC\n", encoding="utf-8")
    sections = CsvParser().parse(csv_file, _meta(), "demo")
    assert len(sections) == 1
    assert "parameter | value | unit" in sections[0].text
    assert "max_temp" in sections[0].text


def test_pdf_extracts_text_layer() -> None:
    sections = PdfParser().parse(FIXTURES / "sample.pdf", _meta(), "demo")
    assert sections
    assert "Hello PDF" in sections[0].text
    assert sections[0].page_from == 1


def test_get_parser_selects_by_suffix(tmp_path: Path) -> None:
    assert isinstance(get_parser(Path("a.md")), MarkdownParser)
    assert isinstance(get_parser(Path("a.csv")), CsvParser)
    assert isinstance(get_parser(Path("a.pdf")), PdfParser)
    with pytest.raises(ValueError):
        get_parser(Path("a.docx"))
