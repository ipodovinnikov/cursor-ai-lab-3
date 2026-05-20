"""Rate limiting (Flask-Limiter) on selected routes."""


def test_limited_endpoint_returns_429_after_budget(client):
    for i in range(3):
        r = client.get("/api/v1/limited/ping")
        assert r.status_code == 200, i
    r4 = client.get("/api/v1/limited/ping")
    assert r4.status_code == 429
    data = r4.get_json(silent=True)
    assert data is not None
    assert data.get("error") == "rate_limited"
