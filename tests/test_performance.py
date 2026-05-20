"""
Performance: assert typical API latency stays under budget.

Uses median of several requests after a warm-up. Override with PERF_BUDGET_MS (default 500).
"""

import os
import time

import pytest

BUDGET_MS = float(os.environ.get("PERF_BUDGET_MS", "500"))


def _median(values: list[float]) -> float:
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2


@pytest.mark.performance
def test_health_median_under_budget(client):
    for _ in range(3):
        client.get("/api/v1/health")
    samples = []
    for _ in range(9):
        t0 = time.perf_counter()
        r = client.get("/api/v1/health")
        samples.append((time.perf_counter() - t0) * 1000)
        assert r.status_code == 200
    assert _median(samples) < BUDGET_MS


@pytest.mark.performance
def test_single_health_request_under_one_second(client):
    t0 = time.perf_counter()
    r = client.get("/api/v1/health")
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert r.status_code == 200
    assert elapsed_ms < 1000.0


@pytest.mark.performance
def test_products_list_median_under_budget(client, user_headers):
    path = "/api/v1/products"
    for _ in range(3):
        client.get(path, headers=user_headers)
    samples = []
    for _ in range(9):
        t0 = time.perf_counter()
        r = client.get(path, headers=user_headers)
        samples.append((time.perf_counter() - t0) * 1000)
        assert r.status_code == 200
    assert _median(samples) < BUDGET_MS
