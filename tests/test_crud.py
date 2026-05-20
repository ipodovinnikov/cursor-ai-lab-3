"""CRUD smoke tests across users, products, and orders."""

from tests.conftest import login


def test_user_crud_update_profile(client, user_headers):
    r = client.put(
        "/api/v1/users/2",
        headers=user_headers,
        json={"full_name": "CRUD Updated"},
    )
    assert r.status_code == 200
    assert r.get_json()["full_name"] == "CRUD Updated"


def test_product_crud_admin_flow(client, admin_headers):
    r = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"sku": "CRUD-1", "name": "CRUD Item", "price_cents": 100, "stock": 2},
    )
    assert r.status_code == 201
    pid = r.get_json()["id"]

    r2 = client.get(f"/api/v1/products/{pid}", headers=admin_headers)
    assert r2.status_code == 200

    r3 = client.put(
        f"/api/v1/products/{pid}",
        headers=admin_headers,
        json={"name": "Renamed", "stock": 5},
    )
    assert r3.status_code == 200
    assert r3.get_json()["name"] == "Renamed"
    assert r3.get_json()["stock"] == 5

    r4 = client.delete(f"/api/v1/products/{pid}", headers=admin_headers)
    assert r4.status_code == 204
    assert client.get(f"/api/v1/products/{pid}", headers=admin_headers).status_code == 404


def test_order_crud_user_create_read_update(client, user_headers):
    r = client.post(
        "/api/v1/orders",
        headers=user_headers,
        json={"status": "pending", "total_cents": 1234},
    )
    assert r.status_code == 201
    oid = r.get_json()["id"]

    r2 = client.get(f"/api/v1/orders/{oid}", headers=user_headers)
    assert r2.status_code == 200

    r3 = client.put(
        f"/api/v1/orders/{oid}",
        headers=user_headers,
        json={"status": "cancelled"},
    )
    assert r3.status_code == 200
    assert r3.get_json()["status"] == "cancelled"


def test_order_list_scoped_to_user(client, user_headers):
    client.post(
        "/api/v1/orders",
        headers=user_headers,
        json={"status": "pending", "total_cents": 1},
    )
    r = client.get("/api/v1/orders", headers=user_headers)
    assert r.status_code == 200
    for row in r.get_json():
        assert row["user_id"] == 2


def test_register_create_token_read_profile(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "cruduser@example.com",
            "password": "password1",
            "full_name": "CRUD Reg",
        },
    )
    assert reg.status_code == 201
    uid = reg.get_json()["id"]
    token = login(client, "cruduser@example.com", "password1")
    h = {"Authorization": f"Bearer {token}"}
    lst = client.get("/api/v1/users", headers=h)
    assert lst.status_code == 403
    me = client.get(f"/api/v1/users/{uid}", headers=h)
    assert me.status_code == 200
    assert me.get_json()["email"] == "cruduser@example.com"
