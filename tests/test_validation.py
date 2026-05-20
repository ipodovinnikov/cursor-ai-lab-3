"""Input validation (422 and related client errors)."""


def test_register_missing_fields(client):
    r = client.post("/api/v1/auth/register", json={})
    assert r.status_code == 422


def test_product_create_invalid_price_type(client, admin_headers):
    r = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"sku": "BAD", "name": "N", "price_cents": "free", "stock": 0},
    )
    assert r.status_code == 422


def test_product_create_negative_stock(client, admin_headers):
    r = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"sku": "BAD2", "name": "N", "price_cents": 1, "stock": -1},
    )
    assert r.status_code == 422


def test_user_update_invalid_role_value(client, admin_headers):
    r = client.put(
        "/api/v1/users/2",
        headers=admin_headers,
        json={"role": "superuser"},
    )
    assert r.status_code == 422


def test_order_create_negative_total(client, user_headers):
    r = client.post(
        "/api/v1/orders",
        headers=user_headers,
        json={"status": "pending", "total_cents": -1},
    )
    assert r.status_code == 422
