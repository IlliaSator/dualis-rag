"""CRAG package: sufficiency grading, decision table, refinement, conflicts."""

from __future__ import annotations

from dualis.crag.conflict import detect_conflicts, resolve_conflicts
from dualis.crag.decision import decide
from dualis.crag.grader import SufficiencyGrader
from dualis.crag.metrics import CragMetrics, compute_metrics
from dualis.crag.pipeline import CragPipeline, CragResult
from dualis.crag.refine import RefinementLoop

__all__ = [
    "CragMetrics",
    "CragPipeline",
    "CragResult",
    "RefinementLoop",
    "SufficiencyGrader",
    "compute_metrics",
    "decide",
    "detect_conflicts",
    "resolve_conflicts",
]
