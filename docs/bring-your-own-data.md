# Bring your own data

The demo corpus (pumps, compressors, failure codes, permits) is **synthetic** — it
exists only to show citations, conflicts and cross-handbook links. Replace it with
your own data.

## 1. Create a manifest per handbook (YAML)

```yaml
handbook:
  id: equipment            # or operations
  title: My Equipment Handbook
  authority: primary
  owner: Engineering
  default_acl: [demo-users]
  language: en             # en | ru | multi
  profile: equipment_profile   # or operations_profile
  source: { type: local, path: data/my/equipment }

documents:
  - doc_id: my-manual-1
    file: manual.md        # .md | .csv | .pdf
    title: My Manual
    doc_type: manual
    version: "1.0"
    effective_from: 2025-01-01
    effective_to: null
    language: en
    authority: primary
    acl_groups: [demo-users]
```

## 2. Ingest

```bash
uv run dualis ingest --manifest path/to/manifest.yaml --base-dir path/to/files
```

Repeat for the second handbook, then ask questions (web/CLI/API).

## Behaviour

- **Idempotent** — re-ingesting the same manifest is a no-op (deterministic UUIDv5 ids).
- **Versioned** — a new ingest creates a new collection version and switches the alias atomically; rollback is supported.
- **Formats** — Markdown, CSV, PDF (with a text layer). DOCX/HTML/XLSX are planned.
- **Fidelity** — units, tables and conditions are preserved; low-quality tables are quarantined.
- **Validation** — every document is validated; a run with errors is not activated (no partial index).