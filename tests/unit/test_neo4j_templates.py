"""Unit tests for Neo4j query templates and constraints (no server needed)."""

from __future__ import annotations

from dualis.storage.neo4j import ALLOWED_RELS, BRIDGE_QUERY, CONSTRAINTS


def test_bridge_query_is_parameterized() -> None:
    assert "$tenant_id" in BRIDGE_QUERY
    assert "$canonical_ids" in BRIDGE_QUERY
    assert "$limit" in BRIDGE_QUERY
    # No string concatenation / interpolation of user input.
    assert "%" not in BRIDGE_QUERY
    assert "+ $canonical_ids" not in BRIDGE_QUERY


def test_constraints_are_idempotent() -> None:
    assert CONSTRAINTS
    for statement in CONSTRAINTS:
        assert "IF NOT EXISTS" in statement


def test_allowed_rels_is_a_fixed_allowlist() -> None:
    assert "RESOLVED_BY" in ALLOWED_RELS
    assert "GOVERNED_BY" in ALLOWED_RELS
    assert isinstance(ALLOWED_RELS, frozenset)
