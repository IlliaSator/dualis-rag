"""Tests for package metadata and CLI."""

from __future__ import annotations

from typer.testing import CliRunner

import dualis
from dualis.cli import app

runner = CliRunner()


def test_version_is_semver() -> None:
    parts = dualis.__version__.split(".")
    assert len(parts) == 3
    assert all(part.isdigit() for part in parts)


def test_cli_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert dualis.__version__ in result.stdout


def test_cli_help_lists_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "ingest" in result.stdout
    assert "stats" in result.stdout
