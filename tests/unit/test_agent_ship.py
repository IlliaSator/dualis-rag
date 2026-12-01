"""Unit tests for the ship helper's pure logic (no git invoked)."""

from __future__ import annotations

import agent_ship


def test_parse_paths_splits_commas_and_spaces() -> None:
    assert agent_ship.parse_paths("a.py, b.py  c.py") == ["a.py", "b.py", "c.py"]
    assert agent_ship.parse_paths("") == []


def test_forbidden_paths() -> None:
    assert agent_ship.is_forbidden_path(".env")
    assert agent_ship.is_forbidden_path("config/.env.local")
    assert agent_ship.is_forbidden_path("secrets/token.txt")
    assert agent_ship.is_forbidden_path("model.bin")
    assert agent_ship.is_forbidden_path("data/manual.pdf")
    assert not agent_ship.is_forbidden_path("tests/fixtures/scan.pdf")
    assert not agent_ship.is_forbidden_path(".env.example")
    assert not agent_ship.is_forbidden_path("src/dualis/app.py")


def test_valid_conventional_commits() -> None:
    assert agent_ship.is_valid_conventional_commit("feat(api): add SSE endpoint")
    assert agent_ship.is_valid_conventional_commit("fix(crag): stop loop after two actions")
    assert agent_ship.is_valid_conventional_commit("docs(adr): record decision")


def test_invalid_conventional_commits() -> None:
    assert not agent_ship.is_valid_conventional_commit("wip")
    assert not agent_ship.is_valid_conventional_commit("update stuff")
    assert not agent_ship.is_valid_conventional_commit("feat: bad subject.")
    assert not agent_ship.is_valid_conventional_commit("feat(api): " + "x" * 80)
