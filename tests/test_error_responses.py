"""HTTP error responses: 404, 400/422 for bad JSON, 405, 500 (test-only route)."""


def test_404_unknown_route_json_shape(client):
    r = client.get("/api/v1/does-not-exist")
    assert r.status_code == 404
    body = r.get_json()
    assert body["error"] == "not_found"


def test_404_product(client, user_headers):
    r = client.get("/api/v1/products/999999", headers=user_headers)
    assert r.status_code == 404


def test_bad_json_body_returns_400_or_422(client):
    r = client.post(
        "/api/v1/auth/register",
        data="{not-json",
        content_type="application/json",
    )
    assert r.status_code in (400, 422)


def test_405_method_not_allowed(client):
    r = client.patch("/api/v1/health")
    assert r.status_code == 405


def test_500_internal_error_json_shape(client):
    r = client.get("/api/v1/__pytest__/server-error")
    assert r.status_code == 500
    body = r.get_json()
    assert body["error"] == "internal_error"
    assert "message" in body
