"""Product catalog CRUD."""


def test_list_products_authenticated(client, user_headers):
    r = client.get("/api/v1/products", headers=user_headers)
    assert r.status_code == 200
    assert isinstance(r.get_json(), list)
    assert len(r.get_json()) >= 1


def test_get_product_success(client, user_headers):
    r = client.get("/api/v1/products/1", headers=user_headers)
    assert r.status_code == 200
    assert r.get_json()["sku"] == "SKU-1"


def test_get_product_not_found(client, user_headers):
    r = client.get("/api/v1/products/99999", headers=user_headers)
    assert r.status_code == 404


def test_create_product_admin(client, admin_headers):
    r = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"sku": "SKU-NEW", "name": "New", "price_cents": 100, "stock": 5},
    )
    assert r.status_code == 201
    assert r.get_json()["sku"] == "SKU-NEW"


def test_create_product_forbidden_non_admin(client, user_headers):
    r = client.post(
        "/api/v1/products",
        headers=user_headers,
        json={"sku": "X", "name": "Y", "price_cents": 1, "stock": 0},
    )
    assert r.status_code == 403


def test_create_product_validation(client, admin_headers):
    r = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"sku": "", "name": "Y", "price_cents": 1, "stock": 0},
    )
    assert r.status_code == 422


def test_create_product_duplicate_sku(client, admin_headers):
    r = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"sku": "SKU-1", "name": "Dup", "price_cents": 1, "stock": 0},
    )
    assert r.status_code == 409


def test_update_product_put(client, admin_headers):
    r = client.put(
        "/api/v1/products/1",
        headers=admin_headers,
        json={"name": "Renamed", "price_cents": 1500, "stock": 3},
    )
    assert r.status_code == 200
    body = r.get_json()
    assert body["name"] == "Renamed"
    assert body["price_cents"] == 1500
    assert body["stock"] == 3


def test_update_product_negative_price_rejected(client, admin_headers):
    r = client.put("/api/v1/products/1", headers=admin_headers, json={"price_cents": -1})
    assert r.status_code == 422


def test_delete_product_admin(client, admin_headers):
    client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"sku": "DEL-1", "name": "Del", "price_cents": 1, "stock": 0},
    )
    lst = client.get("/api/v1/products", headers=admin_headers).get_json()
    pid = next(p["id"] for p in lst if p["sku"] == "DEL-1")
    r = client.delete(f"/api/v1/products/{pid}", headers=admin_headers)
    assert r.status_code == 204
    assert client.get(f"/api/v1/products/{pid}", headers=admin_headers).status_code == 404
