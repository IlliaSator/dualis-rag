"""Dependency spike: the agent stack must import together.

Skipped automatically when the ``stack`` extra is not installed (e.g. the base
CI job). The dedicated ``dependency-spike`` CI job installs the extra and runs
``scripts/spike_smoke.py``.
"""

from __future__ import annotations

import pytest

MODULES = ["langchain_core", "langgraph", "crewai", "qdrant_client", "neo4j"]


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name: str) -> None:
    pytest.importorskip(name)
    module = __import__(name)
    assert module is not None
