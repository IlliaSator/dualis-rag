"""DUALIS RAG doctor: verify local tooling and service health.

Phase 0 checks the Docker daemon, the four infrastructure services (Postgres,
Redis, Qdrant, Neo4j) and the API health endpoints. Exit code is non-zero if any
required check fails.

Run: ``uv run python scripts/doctor.py`` (or ``make doctor``).
"""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import urllib.request

GREEN = "\033[32m"
RED = "\033[31m"
RESET = "\033[0m"


def _ok(name: str, detail: str = "") -> bool:
    print(f"  {GREEN}OK{RESET}   {name}" + (f" - {detail}" if detail else ""))
    return True


def _fail(name: str, detail: str) -> bool:
    print(f"  {RED}FAIL{RESET} {name} - {detail}")
    return False


def check_tcp(name: str, host: str, port: int, timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return _ok(name, f"{host}:{port}")
    except OSError as exc:
        return _fail(name, f"{host}:{port} unreachable ({exc})")


def check_http(name: str, url: str, timeout: float = 3.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
            if resp.status == 200:
                return _ok(name, f"{url} -> {body[:80]}")
            return _fail(name, f"{url} -> HTTP {resp.status}")
    except Exception as exc:
        return _fail(name, f"{url} unreachable ({exc})")


def check_docker() -> bool:
    try:
        subprocess.run(
            ["docker", "info"],
            capture_output=True,
            timeout=10,
            check=True,
        )
        return _ok("docker daemon")
    except Exception as exc:
        return _fail("docker daemon", f"not running or not installed ({exc})")


def main() -> int:
    print("DUALIS RAG doctor")
    print("Tooling:")
    results: list[bool] = [check_docker()]

    print("Infrastructure:")
    results.append(check_tcp("postgres", "127.0.0.1", 5432))
    results.append(check_tcp("redis", "127.0.0.1", 6379))
    results.append(check_http("qdrant", "http://127.0.0.1:6333/healthz"))
    results.append(check_tcp("neo4j (bolt)", "127.0.0.1", 7687))

    print("API:")
    results.append(check_http("api /health/live", "http://127.0.0.1:8000/health/live"))
    results.append(check_http("api /health/ready", "http://127.0.0.1:8000/health/ready"))

    passed = sum(results)
    total = len(results)
    print(f"\n{passed}/{total} checks passed")
    if passed != total:
        print(json.dumps({"status": "degraded", "passed": passed, "total": total}))
        return 1
    print(json.dumps({"status": "ok", "passed": passed, "total": total}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
