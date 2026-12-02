"""Validation of CrewAI output (§16.4).

The report is rejected if any finding cites an evidence id that was not actually
returned by a tool call during the run (no invented citations).
"""

from __future__ import annotations

from dualis.crew.contracts import CrewReport


def validate_report(report: CrewReport, used_evidence_ids: set[str]) -> list[str]:
    """Return a list of validation errors (empty means valid)."""
    errors: list[str] = []
    allowed = set(report.evidence_ids) | used_evidence_ids
    for finding in report.findings:
        if finding.evidence_id not in allowed:
            errors.append(f"finding cites unknown evidence_id: {finding.evidence_id}")
    for evidence_id in report.evidence_ids:
        if evidence_id not in used_evidence_ids:
            errors.append(f"evidence_id not from a tool call: {evidence_id}")
    if not report.summary.strip():
        errors.append("empty summary")
    return errors
