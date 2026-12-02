"""Conflict detection and resolution (§14.3-14.5).

Detects cross-handbook conflicts over the same subject+predicate, classifies them
into the 4 types, and applies an explicit precedence rule (never averages).
"""

from __future__ import annotations

from dualis.contracts.crag import (
    ConflictRecord,
    ConflictStatus,
    ConflictType,
    ResolutionRule,
)
from dualis.contracts.facts import Fact

INTERVAL_PREDICATES = {"maintenance_interval", "inspection_interval"}
THRESHOLD_PREFIXES = ("max_", "min_", "limit_", "threshold_")


def _classify(predicate: str, left: Fact, right: Fact) -> ConflictType:
    if predicate in INTERVAL_PREDICATES:
        return ConflictType.interval
    if (left.unit_normalized or left.unit) != (right.unit_normalized or right.unit):
        return ConflictType.unit
    if predicate.startswith(THRESHOLD_PREFIXES) or (
        left.value_number is not None and right.value_number is not None
    ):
        return ConflictType.threshold
    return ConflictType.version


def _severity(conflict_type: ConflictType) -> str:
    return "high" if conflict_type in {ConflictType.interval, ConflictType.threshold} else "medium"


def detect_conflicts(facts: list[Fact]) -> list[ConflictRecord]:
    groups: dict[tuple[str, str], list[Fact]] = {}
    for fact in facts:
        if not fact.active:
            continue
        groups.setdefault((fact.subject_id, fact.predicate), []).append(fact)

    conflicts: list[ConflictRecord] = []
    for (subject_id, predicate), group in groups.items():
        by_handbook: dict[str, Fact] = {}
        for fact in group:
            by_handbook.setdefault(fact.handbook_id.value, fact)
        if len(by_handbook) < 2:
            continue
        handbooks = list(by_handbook)
        left = by_handbook[handbooks[0]]
        right = by_handbook[handbooks[1]]
        left_key = (
            left.value_normalized if left.value_normalized is not None else left.value_text,
            left.unit_normalized or left.unit,
        )
        right_key = (
            right.value_normalized if right.value_normalized is not None else right.value_text,
            right.unit_normalized or right.unit,
        )
        if left_key == right_key:
            continue
        conflict_type = _classify(predicate, left, right)
        conflicts.append(
            ConflictRecord(
                conflict_id=f"cf-{subject_id}-{predicate}",
                type=conflict_type,
                severity=_severity(conflict_type),
                left_fact_id=left.fact_id,
                right_fact_id=right.fact_id,
                left_value=left.value_text,
                right_value=right.value_text,
                left_handbook=left.handbook_id.value,
                right_handbook=right.handbook_id.value,
                predicate=predicate,
                status=ConflictStatus.open,
                resolution=ResolutionRule.no_conflict,
            )
        )
    return conflicts


def resolve_conflicts(conflicts: list[ConflictRecord], facts: list[Fact]) -> list[ConflictRecord]:
    by_id = {f.fact_id: f for f in facts}
    for conflict in conflicts:
        left = by_id.get(conflict.left_fact_id)
        right = by_id.get(conflict.right_fact_id)
        if left is None or right is None:
            continue
        if conflict.type is ConflictType.version:
            conflict.resolution = ResolutionRule.newer_version
            conflict.status = ConflictStatus.resolved
        elif bool(left.conditions) != bool(right.conditions):
            conflict.resolution = ResolutionRule.equipment_specific
            conflict.status = ConflictStatus.resolved
        elif "reference" in {left.handbook_id.value, right.handbook_id.value}:
            conflict.resolution = ResolutionRule.primary_authority
            conflict.status = ConflictStatus.resolved
        else:
            conflict.resolution = ResolutionRule.manual
            conflict.status = ConflictStatus.manual
            conflict.requires_human = True
    return conflicts
