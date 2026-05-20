import pytest

from app import create_app
from app.extensions import db
from app.models import Product, Role, User


@pytest.fixture
def app():
    application = create_app({"TESTING": True, "PROPAGATE_EXCEPTIONS": False})
    yield application


@pytest.fixture(autouse=True)
def _reset_db(app):
    with app.app_context():
        db.drop_all()
        db.create_all()
        admin = User(
            email="admin@example.com",
            full_name="Admin User",
            role=Role.ADMIN,
        )
        admin.set_password("adminpass1")
        user = User(email="user@example.com", full_name="Regular User", role=Role.USER)
        user.set_password("userpass12")
        db.session.add_all([admin, user])
        db.session.commit()
        db.session.add(Product(sku="SKU-1", name="Widget", price_cents=999, stock=10))
        db.session.commit()
    yield


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email: str, password: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["access_token"]


@pytest.fixture
def admin_headers(client):
    token = login(client, "admin@example.com", "adminpass1")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user_headers(client):
    token = login(client, "user@example.com", "userpass12")
    return {"Authorization": f"Bearer {token}"}
