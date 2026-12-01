"""Contract tests for health endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from dualis import __version__
from dualis.api.app import create_app


def test_live_returns_ok() -> None:
    client = TestClient(create_app())
    resp = client.get("/health/live")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["version"] == __version__


def test_ready_returns_ok_with_checks() -> None:
    client = TestClient(create_app())
    resp = client.get("/health/ready")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert isinstance(body["checks"], dict)


def test_openapi_exposes_health_paths() -> None:
    client = TestClient(create_app())
    schema = client.get("/openapi.json").json()
    assert "/health/live" in schema["paths"]
    assert "/health/ready" in schema["paths"]
