"""Rule-based sufficiency grader (§14.1).

Grades the retrieved evidence against the query's required slots. Deterministic
and testable offline; an LLM grader can be added later behind the same interface.
"""

from __future__ import annotations

import re

from dualis.contracts.crag import ConflictRecord, GraderResult, SufficiencyGrade
from dualis.contracts.evidence import Evidence
from dualis.contracts.query import QueryAnalysis

NUMBER_RE = re.compile(r"(?<![A-Za-z0-9-])-?\d+(?:\.\d+)?")

PARAMETER_INTENTS = {"parameter_lookup"}
PROCEDURE_INTENTS = {"procedure", "troubleshooting"}


def _slot_present(slot: str, evidence: list[Evidence]) -> bool:
    lowered = slot.lower()
    compact = lowered.replace("-", "").replace(" ", "")
    for ev in evidence:
        text = ev.text.lower()
        if lowered in text or compact in text.replace("-", "").replace(" ", ""):
            return True
    return False


class SufficiencyGrader:
    def grade(
        self,
        analysis: QueryAnalysis,
        evidence: list[Evidence],
        conflicts: list[ConflictRecord] | None = None,
    ) -> GraderResult:
        conflicts = conflicts or []
        if analysis.intent in {"out_of_scope", "meta"}:
            return GraderResult(
                grade=SufficiencyGrade.out_of_scope,
                confidence=0.95,
                reasons=[f"intent:{analysis.intent}"],
            )

        if not evidence:
            return GraderResult(
                grade=SufficiencyGrade.insufficient,
                confidence=0.9,
                reasons=["no_evidence"],
                missing_slots=["*"],
            )

        if conflicts:
            return GraderResult(
                grade=SufficiencyGrade.conflict,
                confidence=0.85,
                reasons=[f"conflict:{c.conflict_id}" for c in conflicts],
                conflict_ids=[c.conflict_id for c in conflicts],
            )

        required = [e.canonical_id for e in analysis.entities if e.canonical_id]
        missing = [slot for slot in required if not _slot_present(slot, evidence)]
        reasons: list[str] = []

        needs_number = analysis.intent in PARAMETER_INTENTS
        has_number = any(NUMBER_RE.search(ev.text) for ev in evidence)
        if needs_number and not has_number:
            missing.append("numeric_value")
            reasons.append("missing_numeric_value")

        needs_step = analysis.intent in PROCEDURE_INTENTS
        has_step = any(
            re.search(r"\bstep\b|\b\d+[.)]\s", ev.text, re.IGNORECASE) for ev in evidence
        )
        if needs_step and not has_step:
            missing.append("procedure_step")
            reasons.append("missing_procedure_step")

        if required:
            coverage = (len(required) - len([m for m in missing if m in required])) / len(required)
        else:
            coverage = 1.0 if evidence else 0.0

        if coverage >= 0.8 and not missing:
            grade = SufficiencyGrade.sufficient
            reasons.append("all_slots_covered")
        elif coverage >= 0.4:
            grade = SufficiencyGrade.partial
            reasons.append("partial_slots")
        else:
            grade = SufficiencyGrade.insufficient
            reasons.append("insufficient_slots")

        confidence = round(0.5 + 0.5 * coverage, 3)
        return GraderResult(
            grade=grade,
            confidence=confidence,
            reasons=reasons,
            missing_slots=missing,
        )
