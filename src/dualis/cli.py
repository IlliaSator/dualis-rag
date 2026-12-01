"""Command-line entry point for DUALIS RAG.

Phase 0 provides ``dualis --version``. Subcommands (ingest, search, ask, eval,
admin) are added in later phases.
"""

from __future__ import annotations

import argparse
import sys

from dualis import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dualis", description="DUALIS RAG CLI")
    parser.add_argument(
        "--version",
        action="version",
        version=f"dualis {__version__}",
    )
    parser.parse_args(argv)
    print(f"dualis {__version__}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
