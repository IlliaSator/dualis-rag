"""Prometheus metrics registry and counters (§20)."""

from __future__ import annotations

from prometheus_client import CollectorRegistry, Counter

registry = CollectorRegistry()

query_total = Counter("dualis_query_total", "Total queries", registry=registry)
query_abstain_total = Counter("dualis_query_abstain_total", "Total abstentions", registry=registry)
query_conflict_total = Counter(
    "dualis_query_conflict_total", "Total answers with conflicts", registry=registry
)
feedback_total = Counter("dualis_feedback_total", "Total feedback submissions", registry=registry)
