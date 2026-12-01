"""Tests for package metadata and CLI."""

from __future__ import annotations

import pytest

import dualis
from dualis.cli import main


def test_version_is_semver() -> None:
    parts = dualis.__version__.split(".")
    assert len(parts) == 3
    assert all(part.isdigit() for part in parts)


def test_cli_version_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    captured = capsys.readouterr()
    assert exc.value.code == 0
    assert dualis.__version__ in captured.out + captured.err
