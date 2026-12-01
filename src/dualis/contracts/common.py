"""Shared enumerations for DUALIS RAG contracts."""

from __future__ import annotations

from enum import StrEnum


class HandbookId(StrEnum):
    """The two independent handbooks. They are never merged."""

    equipment = "equipment"
    operations = "operations"


class Locale(StrEnum):
    en = "en"
    ru = "ru"


class DocumentLanguage(StrEnum):
    en = "en"
    ru = "ru"
    multi = "multi"


class Authority(StrEnum):
    primary = "primary"
    secondary = "secondary"
    reference = "reference"


class DocumentStatus(StrEnum):
    active = "active"
    superseded = "superseded"
    quarantined = "quarantined"


class ChunkType(StrEnum):
    text = "text"
    table = "table"
    parameter = "parameter"
    procedure = "procedure"
    warning = "warning"
    role = "role"
    definition = "definition"


class FactType(StrEnum):
    parameter = "parameter"
    failure_code = "failure_code"
    interval = "interval"
    procedure_step = "procedure_step"
    role_requirement = "role_requirement"


class EntityType(StrEnum):
    equipment = "equipment"
    component = "component"
    failure_code = "failure_code"
    parameter = "parameter"
    procedure = "procedure"
    role = "role"
    regulation = "regulation"
    permit = "permit"


class IngestionStatus(StrEnum):
    staged = "staged"
    validating = "validating"
    active = "active"
    failed_activation = "failed_activation"
    quarantined = "quarantined"


class IndexStatus(StrEnum):
    staged = "staged"
    active = "active"
    superseded = "superseded"
    failed = "failed"
