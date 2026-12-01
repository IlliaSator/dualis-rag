"""Manifest loading and validation (§11.2)."""

from __future__ import annotations

from pathlib import Path

import yaml

from dualis.contracts.manifest import HandbookManifest, ManifestDocument


def load_manifest(path: Path) -> HandbookManifest:
    """Load and validate a handbook manifest YAML file."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"manifest must be a mapping: {path}")
    return HandbookManifest.model_validate(data)


def resolve_documents(
    manifest: HandbookManifest, base_dir: Path
) -> list[tuple[ManifestDocument, Path]]:
    """Resolve each manifest document to an existing file path."""
    resolved: list[tuple[ManifestDocument, Path]] = []
    missing: list[str] = []
    for doc in manifest.documents:
        path = base_dir / doc.file
        if not path.is_file():
            missing.append(f"{doc.doc_id}: {path}")
            continue
        resolved.append((doc, path))
    if missing:
        raise FileNotFoundError("missing manifest files: " + ", ".join(missing))
    return resolved
