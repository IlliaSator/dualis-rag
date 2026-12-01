"""Unit tests for manifest loading and validation."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from dualis.ingestion.manifest import load_manifest, resolve_documents

VALID = {
    "id": "equipment",
    "title": "Equipment and Failure Handbook",
    "authority": "primary",
    "owner": "Engineering",
    "default_acl": ["demo-users"],
    "language": "en",
    "profile": "equipment_profile",
    "source": {"type": "local", "path": "data/demo/equipment"},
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


def _write(tmp_path: Path, data: dict) -> Path:
    path = tmp_path / "manifest.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


def test_load_valid_manifest(tmp_path: Path) -> None:
    manifest = load_manifest(_write(tmp_path, VALID))
    assert manifest.id.value == "equipment"
    assert manifest.documents[0].doc_id == "eq-m-017"


def test_missing_required_field_rejected(tmp_path: Path) -> None:
    data = {
        **VALID,
        "documents": [{k: v for k, v in VALID["documents"][0].items() if k != "owner"}],
    }
    # owner is not a document field; drop a required one instead
    doc = dict(VALID["documents"][0])
    del doc["version"]
    data["documents"] = [doc]
    with pytest.raises(ValidationError):
        load_manifest(_write(tmp_path, data))


def test_resolve_documents_missing_file(tmp_path: Path) -> None:
    manifest = load_manifest(_write(tmp_path, VALID))
    with pytest.raises(FileNotFoundError):
        resolve_documents(manifest, tmp_path)


def test_resolve_documents_ok(tmp_path: Path) -> None:
    (tmp_path / "eq-m-017.md").write_text("# hi", encoding="utf-8")
    manifest = load_manifest(_write(tmp_path, VALID))
    resolved = resolve_documents(manifest, tmp_path)
    assert resolved[0][1].name == "eq-m-017.md"


def test_nested_handbook_form(tmp_path: Path) -> None:
    nested = {
        "handbook": {k: v for k, v in VALID.items() if k != "documents"},
        "documents": VALID["documents"],
    }
    manifest = load_manifest(_write(tmp_path, nested))
    assert manifest.id.value == "equipment"
    assert manifest.documents[0].doc_id == "eq-m-017"


def test_real_demo_manifests_load() -> None:
    base = Path(__file__).parent.parent.parent / "data" / "demo"
    equipment = load_manifest(base / "manifest.equipment.yaml")
    operations = load_manifest(base / "manifest.operations.yaml")
    assert equipment.id.value == "equipment"
    assert len(equipment.documents) == 3
    assert operations.id.value == "operations"
    assert len(operations.documents) == 3
    # The demo corpus is English-first.
    assert all(d.language.value == "en" for d in equipment.documents + operations.documents)
