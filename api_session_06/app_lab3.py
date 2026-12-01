from flask import Flask, request, jsonify
from flask_jwt_extended import (
    JWTManager, create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman
import bcrypt
import os
import re
import sqlite3

app = Flask(__name__)
app.config.update(
    JWT_SECRET_KEY=os.environ["JWT_SECRET"],
    MAX_CONTENT_LENGTH=4096,
    JWT_ACCESS_TOKEN_EXPIRES=900,
    JWT_REFRESH_TOKEN_EXPIRES=2592000,
    JWT_ALGORITHM="HS256"
)
jwt = JWTManager(app)
Talisman(app, force_https=True,
         strict_transport_security=True,
         content_security_policy={"default-src": "'none'"})
limiter = Limiter(get_remote_address, app=app,
    storage_uri="memory://",
    default_limits=["200/hour", "50/minute"],
    headers_enabled=True)

conn = sqlite3.connect(":memory:", check_same_thread=False)
conn.row_factory = sqlite3.Row

conn.execute("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY,
        email TEXT,
        pwd_hash BLOB
    )
""")

conn.executemany(
    "INSERT INTO users VALUES (?, ?, ?)",
    [
        (
            1,
            "an@vnu.edu.vn",
            bcrypt.hashpw(b"secret123", bcrypt.gensalt())
        ),
        (
            2,
            "dung@vnu.edu.vn",
            bcrypt.hashpw(b"secret123", bcrypt.gensalt())
        )
    ]
)
conn.commit()

class Database:
    def fetchone(self, sql, params):
        return conn.execute(sql, params).fetchone()


db = Database()

permissions = {
    1: {"roles": ["customer"], "scopes": ["orders:read"]},
    2: {"roles": ["customer"], "scopes": []}
}

orders = [
    {"id": 101, "owner_id": 1, "item": "Book A"},
    {"id": 202, "owner_id": 2, "item": "Book B"}
]


def load_permissions(user_id):
    return permissions[int(user_id)]


def orders_by_owner(user_id):
    result = []
    for order in orders:
        if str(order["owner_id"]) == str(user_id):
            result.append(order)
    return result

redis = {}

@jwt.token_in_blocklist_loader
def check_revoked(_h, claims):
    jti = claims["jti"]
    return redis.get(
        f"revoked:{jti}"
    ) is not None

@app.errorhandler(429)
def too_many(e):
    return jsonify(error="too many requests"), 429


@app.post("/api/auth/login")
@limiter.limit("5/minute;20/hour", key_func=get_remote_address)
def login():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="invalid_input"), 400

    email = body.get("email")
    pwd = body.get("password")
    if (not isinstance(email, str) or len(email) > 254
            or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
            or not isinstance(pwd, str) or not pwd):
        return jsonify(error="invalid_input"), 400

    try:
        email.encode()
        pwd = pwd.encode()
    except UnicodeEncodeError:
        return jsonify(error="invalid_input"), 400
    if len(pwd) > 72:
        return jsonify(error="invalid_input"), 400

    user = db.fetchone(
        "SELECT id, pwd_hash FROM users WHERE email=?",
        (email,))
    if not user or not bcrypt.checkpw(pwd, user["pwd_hash"]):
        return jsonify(error="invalid_credentials"), 401

    claims = load_permissions(user["id"])
    uid = str(user["id"])
    return jsonify(
        access=create_access_token(
            identity=uid, additional_claims=claims),
        refresh=create_refresh_token(
            identity=uid, additional_claims=claims)
    )

@app.get("/api/orders")
@jwt_required()
def list_orders():
    uid = get_jwt_identity()
    claims = get_jwt()
    if "orders:read" not in claims.get("scopes", []):
        return jsonify(error="insufficient_scope"), 403
    return jsonify(orders_by_owner(uid))


@app.post("/api/auth/refresh")
@jwt_required(refresh=True)
def refresh():
    claims = load_permissions(get_jwt_identity())
    return jsonify(access=create_access_token(
        identity=get_jwt_identity(), additional_claims=claims))

if __name__ == "__main__":
    app.run(ssl_context="adhoc")