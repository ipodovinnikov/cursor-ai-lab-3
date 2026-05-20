"""JWT / Bearer authentication: valid tokens, invalid or malformed credentials."""

from datetime import datetime, timedelta, timezone

import jwt


def _token_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_valid_bearer_token_accesses_protected_resource(client, user_headers):
    r = client.get("/api/v1/products", headers=user_headers)
    assert r.status_code == 200
    assert isinstance(r.get_json(), list)


def test_missing_authorization_header_returns_401(client):
    r = client.get("/api/v1/products")
    assert r.status_code == 401


def test_malformed_authorization_header_no_bearer(client):
    r = client.get(
        "/api/v1/products",
        headers={"Authorization": "NotBearer xyz"},
    )
    assert r.status_code == 401


def test_empty_bearer_token_returns_401_or_422(client):
    r = client.get(
        "/api/v1/products",
        headers={"Authorization": "Bearer "},
    )
    assert r.status_code in (401, 422)


def test_garbage_jwt_token_returns_401_or_422(client):
    r = client.get(
        "/api/v1/products",
        headers={"Authorization": "Bearer not.a.valid.jwt"},
    )
    assert r.status_code in (401, 422)


def test_wrong_signing_secret_returns_401_or_422(app, client):
    now = datetime.now(timezone.utc)
    bad = jwt.encode(
        {"sub": "2", "exp": now + timedelta(hours=1)},
        "completely-wrong-secret-key-not-used-by-app!!",
        algorithm="HS256",
    )
    r = client.get("/api/v1/products", headers=_token_headers(bad))
    assert r.status_code in (401, 422)


def test_expired_token_returns_401_or_422(app, client):
    secret = app.config["JWT_SECRET_KEY"]
    exp = datetime.now(timezone.utc) - timedelta(minutes=5)
    expired = jwt.encode(
        {"sub": "2", "exp": exp, "iat": exp - timedelta(hours=1)},
        secret,
        algorithm="HS256",
    )
    r = client.get("/api/v1/products", headers=_token_headers(expired))
    assert r.status_code in (401, 422)


def test_token_for_deleted_user_returns_401(app, client, user_headers):
    """JWT sub valid but user row removed — lookup fails."""
    from app.extensions import db
    from app.models import User

    with app.app_context():
        u = User.query.filter_by(email="user@example.com").first()
        assert u is not None
        db.session.delete(u)
        db.session.commit()

    r = client.get("/api/v1/products", headers=user_headers)
    assert r.status_code == 401
