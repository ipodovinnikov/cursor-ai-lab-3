"""Cross-cutting validation and error response shape."""


def test_error_json_shape_404(client, user_headers):
    r = client.get("/api/v1/products/99999", headers=user_headers)
    assert r.status_code == 404
    body = r.get_json()
    assert "error" in body


def test_error_json_shape_422(client, admin_headers):
    r = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"sku": "A", "name": "", "price_cents": 1, "stock": 0},
    )
    assert r.status_code == 422


def test_method_not_allowed(client):
    r = client.patch("/api/v1/health")
    assert r.status_code == 405


def test_order_invalid_status(client, user_headers):
    r = client.post(
        "/api/v1/orders",
        headers=user_headers,
        json={"status": "not-a-status", "total_cents": 0},
    )
    assert r.status_code == 422


def test_order_invalid_total_type(client, user_headers):
    r = client.post(
        "/api/v1/orders",
        headers=user_headers,
        json={"status": "pending", "total_cents": "lots"},
    )
    assert r.status_code == 422


def test_get_order_not_found(client, user_headers):
    assert client.get("/api/v1/orders/999999", headers=user_headers).status_code == 404
