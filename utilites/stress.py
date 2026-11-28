"""Measure bounded concurrent asset-list requests against the local gateway."""

import argparse
import asyncio
import math
import time
from statistics import median

import httpx

from smoke import ORIGIN, authenticate

MAX_CONCURRENCY = 64
MAX_REQUESTS = 10_000


async def sample(
    client: httpx.AsyncClient, gate: asyncio.Semaphore
) -> tuple[float, bool]:
    """Measure latency after a request acquires a concurrency slot."""
    async with gate:
        started = time.perf_counter()
        try:
            response = await client.get("/api/assets")
            success = response.is_success
        except httpx.RequestError:
            success = False
        return (time.perf_counter() - started) * 1_000, success


async def exercise(token: str, requests: int, concurrency: int) -> int:
    """Print latency, throughput and request failures for one run."""
    gate = asyncio.Semaphore(concurrency)
    async with httpx.AsyncClient(
        base_url=ORIGIN,
        headers={"Authorization": f"Bearer {token}"},
        limits=httpx.Limits(max_connections=concurrency),
        timeout=10,
    ) as client:
        started = time.perf_counter()
        results = await asyncio.gather(*(sample(client, gate) for _ in range(requests)))
        elapsed = time.perf_counter() - started
    latencies = sorted(latency for latency, _ in results)
    failures = sum(not success for _, success in results)
    p95 = latencies[math.ceil(len(latencies) * 0.95) - 1]
    print(
        f"{requests} requests, {failures} failures, {requests / elapsed:.1f} req/s, "
        f"p50={median(latencies):.1f} ms, p95={p95:.1f} ms"
    )
    return int(failures > 0)


def main() -> int:
    """Run the scenario using one newly registered local member."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=int, default=200)
    parser.add_argument("--concurrency", type=int, default=10)
    args = parser.parse_args()
    if not (
        1 <= args.concurrency <= MAX_CONCURRENCY
        and args.concurrency <= args.requests <= MAX_REQUESTS
    ):
        parser.error(
            f"Use 1-{MAX_CONCURRENCY} concurrent requests and "
            f"at most {MAX_REQUESTS:,} requests total."
        )
    with httpx.Client(base_url=ORIGIN, headers={"Origin": ORIGIN}, timeout=15) as client:
        token, _ = authenticate(client)
    return asyncio.run(exercise(token, args.requests, args.concurrency))


if __name__ == "__main__":
    raise SystemExit(main())
