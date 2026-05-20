"""Role-based authorization (admin vs requester)."""


def test_admin_can_list_users(client, admin_headers):
    r = client.get("/api/v1/users", headers=admin_headers)
    assert r.status_code == 200
    assert len(r.get_json()) >= 2


def test_non_admin_cannot_list_users(client, user_headers):
    r = client.get("/api/v1/users", headers=user_headers)
    assert r.status_code == 403
    assert r.get_json()["error"] == "forbidden"


def test_non_admin_cannot_create_product(client, user_headers):
    r = client.post(
        "/api/v1/products",
        headers=user_headers,
        json={"sku": "X", "name": "Y", "price_cents": 1, "stock": 0},
    )
    assert r.status_code == 403


def test_non_admin_cannot_delete_product(client, user_headers, admin_headers):
    client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"sku": "AUTH-DEL", "name": "D", "price_cents": 1, "stock": 0},
    )
    lst = client.get("/api/v1/products", headers=admin_headers).get_json()
    pid = next(p["id"] for p in lst if p["sku"] == "AUTH-DEL")
    r = client.delete(f"/api/v1/products/{pid}", headers=user_headers)
    assert r.status_code == 403


def test_non_admin_cannot_delete_order(client, user_headers, admin_headers):
    cr = client.post(
        "/api/v1/orders",
        headers=user_headers,
        json={"status": "pending", "total_cents": 1},
    )
    oid = cr.get_json()["id"]
    r = client.delete(f"/api/v1/orders/{oid}", headers=user_headers)
    assert r.status_code == 403


def test_admin_can_delete_any_order(client, user_headers, admin_headers):
    cr = client.post(
        "/api/v1/orders",
        headers=user_headers,
        json={"status": "pending", "total_cents": 1},
    )
    oid = cr.get_json()["id"]
    r = client.delete(f"/api/v1/orders/{oid}", headers=admin_headers)
    assert r.status_code == 204
