"""User management: GET, PUT, DELETE and authorization."""


def test_list_users_admin_only(client, admin_headers, user_headers):
    r = client.get("/api/v1/users", headers=admin_headers)
    assert r.status_code == 200
    emails = {u["email"] for u in r.get_json()}
    assert "admin@example.com" in emails

    r2 = client.get("/api/v1/users", headers=user_headers)
    assert r2.status_code == 403


def test_get_own_profile(client, user_headers):
    r = client.get("/api/v1/users/2", headers=user_headers)
    assert r.status_code == 200
    assert r.get_json()["email"] == "user@example.com"


def test_get_other_user_forbidden(client, user_headers):
    r = client.get("/api/v1/users/1", headers=user_headers)
    assert r.status_code == 403


def test_get_user_admin_can_view_any(client, admin_headers):
    r = client.get("/api/v1/users/2", headers=admin_headers)
    assert r.status_code == 200


def test_get_user_not_found(client, admin_headers):
    r = client.get("/api/v1/users/9999", headers=admin_headers)
    assert r.status_code == 404


def test_update_own_profile(client, user_headers):
    r = client.put("/api/v1/users/2", headers=user_headers, json={"full_name": "Updated Name"})
    assert r.status_code == 200
    assert r.get_json()["full_name"] == "Updated Name"


def test_update_other_user_forbidden(client, user_headers):
    r = client.put("/api/v1/users/1", headers=user_headers, json={"full_name": "Hack"})
    assert r.status_code == 403


def test_user_cannot_change_role(client, user_headers):
    r = client.put("/api/v1/users/2", headers=user_headers, json={"role": "admin"})
    assert r.status_code == 403


def test_admin_can_change_role(client, admin_headers):
    r = client.put("/api/v1/users/2", headers=admin_headers, json={"role": "admin"})
    assert r.status_code == 200
    assert r.get_json()["role"] == "admin"


def test_update_user_validation_empty_name(client, user_headers):
    r = client.put("/api/v1/users/2", headers=user_headers, json={"full_name": ""})
    assert r.status_code == 422


def test_delete_user_admin(client, admin_headers):
    client.post(
        "/api/v1/auth/register",
        json={"email": "todelete@example.com", "password": "longenough", "full_name": "T"},
    )
    login_r = client.post(
        "/api/v1/auth/login",
        json={"email": "todelete@example.com", "password": "longenough"},
    )
    uid = None
    # resolve id via admin list
    lst = client.get("/api/v1/users", headers=admin_headers).get_json()
    for u in lst:
        if u["email"] == "todelete@example.com":
            uid = u["id"]
            break
    assert uid
    r = client.delete(f"/api/v1/users/{uid}", headers=admin_headers)
    assert r.status_code == 204


def test_delete_user_forbidden_for_regular(client, admin_headers, user_headers):
    r = client.delete("/api/v1/users/1", headers=user_headers)
    assert r.status_code == 403
