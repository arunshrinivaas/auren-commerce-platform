"""Measure actual ASGI p50/p95/p99 latency and concurrent request handling."""

from __future__ import annotations

import asyncio
import statistics
import time

from httpx import ASGITransport, AsyncClient

from app.main import app


async def main() -> None:
    latencies_ms: list[float] = []
    errors = 0

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        async def _hit(path: str) -> None:
            nonlocal errors
            t0 = time.perf_counter()
            r = await client.get(path)
            dt = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(dt)
            if r.status_code != 200:
                errors += 1

        # 60 concurrent requests across health, ready, products, and personalisation
        paths = [
            "/api/v1/health",
            "/api/v1/ready",
            "/api/v1/products?page_size=12",
            "/api/v1/personalisation/recommendations",
        ] * 15
        t_start = time.perf_counter()
        await asyncio.gather(*(_hit(p) for p in paths))
        total_s = time.perf_counter() - t_start

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[int(0.95 * len(latencies_ms)) - 1]
    p99 = latencies_ms[int(0.99 * len(latencies_ms)) - 1]
    print(
        f"REQUESTS={len(latencies_ms)} ERRORS={errors} TOTAL_S={total_s:.3f} "
        f"P50_MS={p50:.2f} P95_MS={p95:.2f} P99_MS={p99:.2f}"
    )


if __name__ == "__main__":
    asyncio.run(main())
