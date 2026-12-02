"""Dependency spike smoke test (TECHNICAL_SPECIFICATION.md §25.3 step 9).

Verifies that LangChain, LangGraph, CrewAI, Qdrant and Neo4j resolve and import
together in a single environment. Run with the ``stack`` extra installed:

    uv sync --extra dev --extra stack
    uv run python scripts/spike_smoke.py
"""

from __future__ import annotations

import importlib
import sys

MODULES = [
    "langchain_core",
    "langgraph",
    "crewai",
    "qdrant_client",
    "neo4j",
]


def main() -> int:
    failures: list[str] = []
    for name in MODULES:
        try:
            module = importlib.import_module(name)
        except Exception as exc:
            failures.append(f"{name}: {exc}")
            print(f"  FAIL {name}: {exc}")
            continue
        version = getattr(module, "__version__", "unknown")
        print(f"  OK   {name} {version}")
    if failures:
        print(f"\nSPIKE_FAILED {len(failures)} module(s) failed to import")
        return 1
    print("\nSPIKE_OK all modules import together")
    return 0


if __name__ == "__main__":
    sys.exit(main())
