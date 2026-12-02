"""Rule-based entity and fact extraction (§7.1 SRC-11/SRC-12).

Extraction is deterministic and conservative: it only emits facts it can ground
in the chunk text. The LLM is not used in this phase.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from dualis.contracts.common import EntityType, FactType
from dualis.contracts.documents import Chunk, DocumentMetadata
from dualis.contracts.facts import Entity, Fact
from dualis.ingestion import ids

EQUIPMENT_RE = re.compile(r"\b([NKV]-\d{2,4})\b")
FAILURE_RE = re.compile(r"\b(F-\d{3,4})\b")
PROCEDURE_RE = re.compile(r"\b(OPS-P-\d{3,4})\b")
REGULATION_RE = re.compile(r"\b(OPS-R-\d{3,4})\b")
INTERVAL_RE = re.compile(
    r"every\s+(\d+)\s*(hours?|cycles?|days?|weeks?|months?|years?)", re.IGNORECASE
)
STEP_RE = re.compile(r"^\s*(\d+)[.)]\s+(.*\S)\s*$", re.MULTILINE)
ROLE_RE = re.compile(
    r"(?:required role|role|approved by|authorized by|performed by)\s*[:\-]?\s*([A-Za-z][A-Za-z /]+)",
    re.IGNORECASE,
)
NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")

KNOWN_ROLES = {
    "mechanic",
    "shift supervisor",
    "technician",
    "engineer",
    "safety officer",
    "contractor",
}


@dataclass
class ExtractionResult:
    entities: list[Entity]
    facts: list[Fact]


def _norm_name(name: str) -> str:
    return " ".join(name.lower().split())


def _entity(
    tenant: str, etype: EntityType, canonical: str, name: str, confidence: float = 0.9
) -> Entity:
    return Entity(
        entity_id=ids.entity_id(tenant, etype.value, canonical),
        tenant_id=tenant,
        canonical_id=canonical,
        type=etype,
        name=name,
        normalized_name=_norm_name(name),
        aliases=[],
        confidence=confidence,
    )


def extract_entities(tenant: str, text: str) -> list[Entity]:
    entities: list[Entity] = []
    seen: set[str] = set()
    for match in EQUIPMENT_RE.findall(text):
        key = f"equipment:{match}"
        if key not in seen:
            seen.add(key)
            entities.append(_entity(tenant, EntityType.equipment, match.lower(), match))
    for match in FAILURE_RE.findall(text):
        key = f"failure_code:{match}"
        if key not in seen:
            seen.add(key)
            entities.append(_entity(tenant, EntityType.failure_code, match.lower(), match))
    for match in PROCEDURE_RE.findall(text):
        key = f"procedure:{match}"
        if key not in seen:
            seen.add(key)
            entities.append(_entity(tenant, EntityType.procedure, match.lower(), match))
    for match in REGULATION_RE.findall(text):
        key = f"regulation:{match}"
        if key not in seen:
            seen.add(key)
            entities.append(_entity(tenant, EntityType.regulation, match.lower(), match))
    for match in ROLE_RE.findall(text):
        role = match.strip().lower()
        if role in KNOWN_ROLES and f"role:{role}" not in seen:
            seen.add(f"role:{role}")
            entities.append(_entity(tenant, EntityType.role, role, role.title()))
    return entities


def _make_fact(
    chunk: Chunk,
    fact_type: FactType,
    subject_id: str,
    predicate: str,
    value_text: str,
    value_number: float | None = None,
    unit: str | None = None,
    conditions: str = "",
    confidence: float = 0.85,
) -> Fact:
    value_hash = ids.content_hash(f"{predicate}={value_text}")
    return Fact(
        fact_id=ids.fact_id(chunk.chunk_id, fact_type.value, subject_id, predicate, value_hash),
        tenant_id=chunk.tenant_id,
        handbook_id=chunk.handbook_id,
        fact_type=fact_type,
        subject_id=subject_id,
        predicate=predicate,
        value_text=value_text,
        value_number=value_number,
        unit=unit,
        unit_normalized=unit,
        value_normalized=value_number,
        conditions=conditions,
        confidence=confidence,
        extractor_version=chunk.extractor_version,
        source_chunk_id=chunk.chunk_id,
    )


def _subject_id(chunk: Chunk, entities: list[Entity]) -> str:
    for etype in (
        EntityType.equipment,
        EntityType.failure_code,
        EntityType.procedure,
        EntityType.regulation,
        EntityType.role,
    ):
        for entity in entities:
            if entity.type is etype:
                return entity.entity_id
    return chunk.doc_id


def _table_rows(text: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(set(c) <= {"-", ":", " "} for c in cells):
            continue
        rows.append(cells)
    return rows


def extract_facts(chunk: Chunk, entities: list[Entity]) -> list[Fact]:
    facts: list[Fact] = []
    subject = _subject_id(chunk, entities)
    text = chunk.text

    for code in FAILURE_RE.findall(text):
        facts.append(
            _make_fact(
                chunk, FactType.failure_code, subject, "has_failure_code", code, confidence=0.95
            )
        )

    for value, unit in INTERVAL_RE.findall(text):
        number = float(value)
        facts.append(
            _make_fact(
                chunk,
                FactType.interval,
                subject,
                "maintenance_interval",
                f"{value} {unit}",
                number,
                unit,
            )
        )

    for number, step_text in STEP_RE.findall(text):
        facts.append(
            _make_fact(
                chunk, FactType.procedure_step, subject, f"step_{number}", step_text, confidence=0.8
            )
        )

    for role in ROLE_RE.findall(text):
        role = role.strip().lower()
        if role in KNOWN_ROLES:
            facts.append(
                _make_fact(
                    chunk, FactType.role_requirement, subject, "requires_role", role, confidence=0.8
                )
            )

    if chunk.chunk_type.value == "table":
        rows = _table_rows(text)
        for row in rows[1:]:
            if len(row) >= 2 and row[0] and row[1]:
                number_match = NUMBER_RE.search(row[1])
                facts.append(
                    _make_fact(
                        chunk,
                        FactType.parameter,
                        subject,
                        row[0],
                        row[1],
                        float(number_match.group()) if number_match else None,
                        row[2] if len(row) >= 3 else None,
                        conditions=row[3] if len(row) >= 4 else "",
                    )
                )
    return facts


def extract(chunk: Chunk, metadata: DocumentMetadata, tenant_id: str) -> ExtractionResult:
    entities = extract_entities(tenant_id, chunk.text)
    facts = extract_facts(chunk, entities)
    return ExtractionResult(entities=entities, facts=facts)
