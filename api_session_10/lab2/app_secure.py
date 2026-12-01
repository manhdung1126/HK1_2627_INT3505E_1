# (1) Secrets từ environment
import os, jwt
import sqlite3
from contextlib import closing
from flask import Flask, request, jsonify, g
from flask_talisman import Talisman
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from functools import wraps

app = Flask(__name__)
JWT_SECRET = os.environ["JWT_SECRET"]
DB_URL = os.environ["DATABASE_URL"]
if not DB_URL.startswith("sqlite:///"):
    raise ValueError("DATABASE_URL must start with sqlite:///")

# (2) HTTPS / security headers
Talisman(app, force_https=True,
         strict_transport_security=True,
         content_security_policy={"default-src": "'none'"})
app.config["DEBUG"] = False

# (3) Rate-limit: user đã verify hoặc IP
def client_key():
    a = request.headers.get("Authorization", "")
    if a.startswith("Bearer "):
        try:
            c = jwt.decode(a[7:], JWT_SECRET,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]})
            return "u:" + c["sub"]
        except (jwt.PyJWTError, KeyError): pass
    return "ip:" + get_remote_address()


limiter = Limiter(client_key, app=app,
    storage_uri="redis://redis:6379")

# (4) Decorator: reject invalid JWT
def jwt_required(f):
    @wraps(f)
    def w(*args, **k):
        a = request.headers.get("Authorization", "")
        if not a.startswith("Bearer "):
            return jsonify(err="missing token"), 401
        try:
            g.user = jwt.decode(a[7:], JWT_SECRET,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]})
        except jwt.PyJWTError:
            return jsonify(err="invalid token"), 401
        return f(*args, **k)
    return w


@app.post("/items")
@limiter.limit("10/minute")
@jwt_required
def create_item():
    body = request.get_json(silent=True)
    name = body.get("name") if isinstance(body, dict) else None
    if not isinstance(name, str) or not 1 <= len(name) <= 64:
        return {"err": "invalid name"}, 400
    with closing(sqlite3.connect(DB_URL.removeprefix("sqlite:///"))) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
        row = db.execute("INSERT INTO items (name) VALUES (?)", (name,))
        return {"id": row.lastrowid, "name": name}, 201
