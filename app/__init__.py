from __future__ import annotations

from functools import wraps

from flask import Flask, jsonify, request
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    get_jwt_identity,
    jwt_required,
)

from app.extensions import db, jwt as jwt_ext, limiter
from app.models import Order, Product, Role, User


def create_app(test_config: dict | None = None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long!!"
    app.config["JWT_SECRET_KEY"] = "jwt-test-secret-key-at-least-32-bytes!!"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JSON_SORT_KEYS"] = False
    app.config.setdefault("RATELIMIT_STORAGE_URI", "memory://")
    app.config.setdefault("RATELIMIT_ENABLED", True)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    jwt_ext.init_app(app)
    limiter.init_app(app)

    @jwt_ext.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        uid = int(jwt_data["sub"])
        return db.session.get(User, uid)

    @jwt_ext.additional_claims_loader
    def add_claims(identity):
        user = db.session.get(User, int(identity))
        return {"role": user.role.value if user else Role.USER.value}

    def admin_required(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            from flask_jwt_extended import get_jwt

            claims = get_jwt() or {}
            if claims.get("role") != Role.ADMIN.value:
                return jsonify({"error": "forbidden", "message": "Admin role required"}), 403
            return fn(*args, **kwargs)

        return wrapper

    def current_user_id() -> int:
        return int(get_jwt_identity())

    @app.errorhandler(429)
    def ratelimit_handler(e):
        return (
            jsonify(
                {
                    "error": "rate_limited",
                    "message": getattr(e, "description", "Too many requests"),
                }
            ),
            429,
        )

    @app.errorhandler(404)
    def http404(_e):
        return (
            jsonify(
                {
                    "error": "not_found",
                    "message": "The requested resource was not found.",
                }
            ),
            404,
        )

    @app.post("/api/v1/auth/register")
    @limiter.limit("30 per minute")
    def register():
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        full_name = (data.get("full_name") or "").strip()
        if not email or "@" not in email:
            return jsonify({"error": "validation_error", "message": "Invalid email"}), 422
        if len(password) < 8:
            return jsonify({"error": "validation_error", "message": "Password too short"}), 422
        if not full_name:
            return jsonify({"error": "validation_error", "message": "full_name required"}), 422
        if User.query.filter_by(email=email).first():
            return jsonify({"error": "conflict", "message": "Email already registered"}), 409
        u = User(email=email, full_name=full_name, role=Role.USER)
        u.set_password(password)
        db.session.add(u)
        db.session.commit()
        return jsonify({"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role.value}), 201

    @app.post("/api/v1/auth/login")
    @limiter.limit("10 per minute")
    def login():
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            return jsonify({"error": "unauthorized", "message": "Invalid credentials"}), 401
        token = create_access_token(identity=str(user.id))
        return jsonify({"access_token": token}), 200

    @app.get("/api/v1/users")
    @jwt_required()
    @admin_required
    def list_users():
        users = User.query.order_by(User.id).all()
        return jsonify(
            [
                {"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role.value}
                for u in users
            ]
        )

    @app.get("/api/v1/users/<int:user_id>")
    @jwt_required()
    def get_user(user_id: int):
        uid = current_user_id()
        from flask_jwt_extended import get_jwt

        if get_jwt().get("role") != Role.ADMIN.value and uid != user_id:
            return jsonify({"error": "forbidden", "message": "Cannot view other users"}), 403
        u = db.session.get(User, user_id)
        if not u:
            return jsonify({"error": "not_found", "message": "User not found"}), 404
        return jsonify({"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role.value})

    @app.put("/api/v1/users/<int:user_id>")
    @jwt_required()
    def update_user(user_id: int):
        uid = current_user_id()
        from flask_jwt_extended import get_jwt

        if get_jwt().get("role") != Role.ADMIN.value and uid != user_id:
            return jsonify({"error": "forbidden", "message": "Cannot update other users"}), 403
        u = db.session.get(User, user_id)
        if not u:
            return jsonify({"error": "not_found", "message": "User not found"}), 404
        data = request.get_json(silent=True) or {}
        if "full_name" in data:
            name = (data.get("full_name") or "").strip()
            if not name:
                return jsonify({"error": "validation_error", "message": "full_name empty"}), 422
            u.full_name = name
        if "role" in data and get_jwt().get("role") == Role.ADMIN.value:
            try:
                u.role = Role(data["role"])
            except ValueError:
                return jsonify({"error": "validation_error", "message": "Invalid role"}), 422
        elif "role" in data:
            return jsonify({"error": "forbidden", "message": "Only admin can change role"}), 403
        db.session.commit()
        return jsonify({"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role.value})

    @app.delete("/api/v1/users/<int:user_id>")
    @jwt_required()
    @admin_required
    def delete_user(user_id: int):
        u = db.session.get(User, user_id)
        if not u:
            return jsonify({"error": "not_found", "message": "User not found"}), 404
        db.session.delete(u)
        db.session.commit()
        return "", 204

    @app.get("/api/v1/products")
    @jwt_required()
    @limiter.limit("120 per minute")
    def list_products():
        items = Product.query.order_by(Product.id).all()
        return jsonify(
            [
                {
                    "id": p.id,
                    "sku": p.sku,
                    "name": p.name,
                    "price_cents": p.price_cents,
                    "stock": p.stock,
                }
                for p in items
            ]
        )

    @app.get("/api/v1/products/<int:product_id>")
    @jwt_required()
    def get_product(product_id: int):
        p = db.session.get(Product, product_id)
        if not p:
            return jsonify({"error": "not_found", "message": "Product not found"}), 404
        return jsonify(
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "price_cents": p.price_cents,
                "stock": p.stock,
            }
        )

    @app.post("/api/v1/products")
    @jwt_required()
    @admin_required
    def create_product():
        data = request.get_json(silent=True) or {}
        sku = (data.get("sku") or "").strip()
        name = (data.get("name") or "").strip()
        price_cents = data.get("price_cents")
        stock = data.get("stock", 0)
        if not sku or not name:
            return jsonify({"error": "validation_error", "message": "sku and name required"}), 422
        if not isinstance(price_cents, int) or price_cents < 0:
            return jsonify({"error": "validation_error", "message": "Invalid price_cents"}), 422
        if not isinstance(stock, int) or stock < 0:
            return jsonify({"error": "validation_error", "message": "Invalid stock"}), 422
        if Product.query.filter_by(sku=sku).first():
            return jsonify({"error": "conflict", "message": "SKU exists"}), 409
        p = Product(sku=sku, name=name, price_cents=price_cents, stock=stock)
        db.session.add(p)
        db.session.commit()
        return (
            jsonify(
                {
                    "id": p.id,
                    "sku": p.sku,
                    "name": p.name,
                    "price_cents": p.price_cents,
                    "stock": p.stock,
                }
            ),
            201,
        )

    @app.put("/api/v1/products/<int:product_id>")
    @jwt_required()
    @admin_required
    def update_product(product_id: int):
        p = db.session.get(Product, product_id)
        if not p:
            return jsonify({"error": "not_found", "message": "Product not found"}), 404
        data = request.get_json(silent=True) or {}
        if "name" in data:
            name = (data.get("name") or "").strip()
            if not name:
                return jsonify({"error": "validation_error", "message": "name empty"}), 422
            p.name = name
        if "price_cents" in data:
            pc = data["price_cents"]
            if not isinstance(pc, int) or pc < 0:
                return jsonify({"error": "validation_error", "message": "Invalid price_cents"}), 422
            p.price_cents = pc
        if "stock" in data:
            st = data["stock"]
            if not isinstance(st, int) or st < 0:
                return jsonify({"error": "validation_error", "message": "Invalid stock"}), 422
            p.stock = st
        db.session.commit()
        return jsonify(
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "price_cents": p.price_cents,
                "stock": p.stock,
            }
        )

    @app.delete("/api/v1/products/<int:product_id>")
    @jwt_required()
    @admin_required
    def delete_product(product_id: int):
        p = db.session.get(Product, product_id)
        if not p:
            return jsonify({"error": "not_found", "message": "Product not found"}), 404
        db.session.delete(p)
        db.session.commit()
        return "", 204

    @app.get("/api/v1/orders")
    @jwt_required()
    def list_orders():
        uid = current_user_id()
        from flask_jwt_extended import get_jwt

        q = Order.query
        if get_jwt().get("role") != Role.ADMIN.value:
            q = q.filter_by(user_id=uid)
        orders = q.order_by(Order.id).all()
        return jsonify(
            [
                {"id": o.id, "user_id": o.user_id, "status": o.status, "total_cents": o.total_cents}
                for o in orders
            ]
        )

    @app.post("/api/v1/orders")
    @jwt_required()
    def create_order():
        data = request.get_json(silent=True) or {}
        status = (data.get("status") or "pending").strip()
        total = data.get("total_cents", 0)
        if status not in {"pending", "paid", "cancelled"}:
            return jsonify({"error": "validation_error", "message": "Invalid status"}), 422
        if not isinstance(total, int) or total < 0:
            return jsonify({"error": "validation_error", "message": "Invalid total_cents"}), 422
        o = Order(user_id=current_user_id(), status=status, total_cents=total)
        db.session.add(o)
        db.session.commit()
        return (
            jsonify(
                {"id": o.id, "user_id": o.user_id, "status": o.status, "total_cents": o.total_cents}
            ),
            201,
        )

    @app.get("/api/v1/orders/<int:order_id>")
    @jwt_required()
    def get_order(order_id: int):
        o = db.session.get(Order, order_id)
        if not o:
            return jsonify({"error": "not_found", "message": "Order not found"}), 404
        from flask_jwt_extended import get_jwt

        if get_jwt().get("role") != Role.ADMIN.value and o.user_id != current_user_id():
            return jsonify({"error": "forbidden", "message": "Cannot view this order"}), 403
        return jsonify(
            {"id": o.id, "user_id": o.user_id, "status": o.status, "total_cents": o.total_cents}
        )

    @app.put("/api/v1/orders/<int:order_id>")
    @jwt_required()
    def update_order(order_id: int):
        o = db.session.get(Order, order_id)
        if not o:
            return jsonify({"error": "not_found", "message": "Order not found"}), 404
        from flask_jwt_extended import get_jwt

        role = get_jwt().get("role")
        if role != Role.ADMIN.value and o.user_id != current_user_id():
            return jsonify({"error": "forbidden", "message": "Cannot update this order"}), 403
        data = request.get_json(silent=True) or {}
        if "status" in data:
            st = data["status"]
            if st not in {"pending", "paid", "cancelled"}:
                return jsonify({"error": "validation_error", "message": "Invalid status"}), 422
            if role != Role.ADMIN.value and st not in {"pending", "cancelled"}:
                return jsonify({"error": "forbidden", "message": "Cannot set this status"}), 403
            o.status = st
        if "total_cents" in data and role == Role.ADMIN.value:
            tc = data["total_cents"]
            if not isinstance(tc, int) or tc < 0:
                return jsonify({"error": "validation_error", "message": "Invalid total_cents"}), 422
            o.total_cents = tc
        elif "total_cents" in data:
            return jsonify({"error": "forbidden", "message": "Only admin can change total"}), 403
        db.session.commit()
        return jsonify(
            {"id": o.id, "user_id": o.user_id, "status": o.status, "total_cents": o.total_cents}
        )

    @app.delete("/api/v1/orders/<int:order_id>")
    @jwt_required()
    @admin_required
    def delete_order(order_id: int):
        o = db.session.get(Order, order_id)
        if not o:
            return jsonify({"error": "not_found", "message": "Order not found"}), 404
        db.session.delete(o)
        db.session.commit()
        return "", 204

    @app.get("/api/v1/health")
    def health():
        return jsonify({"status": "ok"})

    @app.route("/api/v1/limited/ping", methods=["GET"])
    @limiter.limit("3 per minute")
    def limited_ping():
        return jsonify({"ok": True})

    if app.config.get("TESTING"):

        @app.get("/api/v1/__pytest__/server-error")
        def pytest_server_error():
            raise RuntimeError("intentional test server error")

    @app.errorhandler(500)
    def handle_500(_e):
        return (
            jsonify(
                {
                    "error": "internal_error",
                    "message": "An unexpected error occurred.",
                }
            ),
            500,
        )

    with app.app_context():
        db.create_all()

    return app
