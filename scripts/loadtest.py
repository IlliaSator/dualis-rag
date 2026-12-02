"""Load test for the query API (Phase 7).

Run: uv run python scripts/loadtest.py
Env: DUALIS_API (default http://localhost:8000), LOAD_N (default 50),
     LOAD_QUERY (default "max temperature N-204").
"""

from __future__ import annotations

import asyncio
import os
import time

import httpx


async def main() -> None:
    base = os.environ.get("DUALIS_API", "http://localhost:8000")
    n = int(os.environ.get("LOAD_N", "50"))
    query = os.environ.get("LOAD_QUERY", "max temperature N-204")
    lat: list[float] = []
    async with httpx.AsyncClient(base_url=base, timeout=30.0) as client:
        await client.post("/query", json={"query": query})
        for _ in range(n):
            start = time.perf_counter()
            resp = await client.post("/query", json={"query": query})
            lat.append((time.perf_counter() - start) * 1000)
            if resp.status_code != 200:
                print(f"error: {resp.status_code}")
    lat.sort()

    def pct(p: float) -> float:
        return lat[int(len(lat) * p) - 1]

    print(f"n={len(lat)} p50={pct(0.5):.0f}ms p95={pct(0.95):.0f}ms p99={pct(0.99):.0f}ms")


if __name__ == "__main__":
    asyncio.run(main())
