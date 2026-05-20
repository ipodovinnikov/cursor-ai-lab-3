"""Authentication: register, login, JWT usage."""


def test_register_success(client):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new@example.com",
            "password": "longenough",
            "full_name": "New User",
        },
    )
    assert r.status_code == 201
    body = r.get_json()
    assert body["email"] == "new@example.com"
    assert body["full_name"] == "New User"
    assert body["role"] == "user"


def test_register_duplicate_email(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "dup@example.com",
            "password": "longenough",
            "full_name": "A",
        },
    )
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": "dup@example.com",
            "password": "longenough2",
            "full_name": "B",
        },
    )
    assert r.status_code == 409
    assert r.get_json()["error"] == "conflict"


def test_register_invalid_email(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "longenough", "full_name": "X"},
    )
    assert r.status_code == 422


def test_register_short_password(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "x@y.com", "password": "short", "full_name": "X"},
    )
    assert r.status_code == 422


def test_login_success(client):
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "userpass12"},
    )
    assert r.status_code == 200
    assert "access_token" in r.get_json()


def test_login_invalid_credentials(client):
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "wrongpassword"},
    )
    assert r.status_code == 401


def test_protected_route_without_token(client):
    r = client.get("/api/v1/products")
    assert r.status_code == 401
