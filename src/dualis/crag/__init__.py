"""CRAG package: sufficiency grading, decision table, refinement, conflicts."""

from __future__ import annotations

from dualis.crag.decision import decide
from dualis.crag.grader import SufficiencyGrader

__all__ = ["SufficiencyGrader", "decide"]
