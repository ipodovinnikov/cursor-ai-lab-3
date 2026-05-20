"""Orders: create, list scope, GET, PUT, DELETE."""


def test_create_order_post(client, user_headers):
    r = client.post(
        "/api/v1/orders",
        headers=user_headers,
        json={"status": "pending", "total_cents": 5000},
    )
    assert r.status_code == 201
    body = r.get_json()
    assert body["status"] == "pending"
    assert body["total_cents"] == 5000
    assert body["user_id"] == 2


def test_list_orders_user_sees_only_own(client, user_headers, admin_headers):
    client.post("/api/v1/orders", headers=user_headers, json={"status": "pending", "total_cents": 1})
    r = client.get("/api/v1/orders", headers=user_headers)
    assert r.status_code == 200
    for o in r.get_json():
        assert o["user_id"] == 2

    r2 = client.get("/api/v1/orders", headers=admin_headers)
    assert r2.status_code == 200
    user_ids = {o["user_id"] for o in r2.get_json()}
    assert 1 in user_ids or 2 in user_ids


def test_get_order_owner(client, user_headers):
    cr = client.post(
        "/api/v1/orders", headers=user_headers, json={"status": "pending", "total_cents": 10}
    )
    oid = cr.get_json()["id"]
    r = client.get(f"/api/v1/orders/{oid}", headers=user_headers)
    assert r.status_code == 200


def test_get_order_other_user_forbidden(client, user_headers, admin_headers):
    cr = client.post(
        "/api/v1/orders", headers=admin_headers, json={"status": "pending", "total_cents": 10}
    )
    oid = cr.get_json()["id"]
    r = client.get(f"/api/v1/orders/{oid}", headers=user_headers)
    assert r.status_code == 403


def test_update_order_owner_pending_cancel(client, user_headers):
    cr = client.post(
        "/api/v1/orders", headers=user_headers, json={"status": "pending", "total_cents": 10}
    )
    oid = cr.get_json()["id"]
    r = client.put(f"/api/v1/orders/{oid}", headers=user_headers, json={"status": "cancelled"})
    assert r.status_code == 200
    assert r.get_json()["status"] == "cancelled"


def test_update_order_user_cannot_set_paid(client, user_headers):
    cr = client.post(
        "/api/v1/orders", headers=user_headers, json={"status": "pending", "total_cents": 10}
    )
    oid = cr.get_json()["id"]
    r = client.put(f"/api/v1/orders/{oid}", headers=user_headers, json={"status": "paid"})
    assert r.status_code == 403


def test_update_order_admin_can_set_total(client, admin_headers, user_headers):
    cr = client.post(
        "/api/v1/orders", headers=user_headers, json={"status": "pending", "total_cents": 1}
    )
    oid = cr.get_json()["id"]
    r = client.put(
        f"/api/v1/orders/{oid}", headers=admin_headers, json={"total_cents": 999, "status": "paid"}
    )
    assert r.status_code == 200
    body = r.get_json()
    assert body["total_cents"] == 999
    assert body["status"] == "paid"


def test_delete_order_admin_only(client, user_headers, admin_headers):
    cr = client.post(
        "/api/v1/orders", headers=user_headers, json={"status": "pending", "total_cents": 1}
    )
    oid = cr.get_json()["id"]
    assert client.delete(f"/api/v1/orders/{oid}", headers=user_headers).status_code == 403
    assert client.delete(f"/api/v1/orders/{oid}", headers=admin_headers).status_code == 204
