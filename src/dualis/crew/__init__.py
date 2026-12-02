"""CrewAI deep-investigation package (nested, read-only, fallback-safe)."""

from __future__ import annotations

from dualis.crew.contracts import CrewConfig, CrewReport, DeepResult, Finding
from dualis.crew.runner import CrewAIRunner, DeepInvestigator
from dualis.crew.tools import ReadonlyTools
from dualis.crew.validation import validate_report

__all__ = [
    "CrewAIRunner",
    "CrewConfig",
    "CrewReport",
    "DeepInvestigator",
    "DeepResult",
    "Finding",
    "ReadonlyTools",
    "validate_report",
]
