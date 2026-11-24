from functools import wraps
from flask import Flask, jsonify, make_response, request

app = Flask(__name__)

LATEST = "2"
SUPPORTED = {"1", "2", "2024-06-20"}
USERS = {
    1: {
        "first_name": "Bui",
        "last_name": "Dinh Canh",
        "email": "bdc@vnu.vn",
    }
}

def api_version(supported=SUPPORTED, default=LATEST):
    def decorate(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            version = request.headers.get("X-API-Version", default)
            if version not in supported:
                return jsonify(error="unsupported version"), 400

            response = make_response(fn(version, *args, **kwargs))
            response.headers["X-API-Version-Served"] = version
            return response
        return wrapper
    return decorate


@app.get("/users/<int:uid>")
@api_version()
def get_user(version, uid):
    user = USERS.get(uid)

    if user is None:
        return {"error": "not found"}, 404

    if version == "1":
        return {
            "id": uid,
            "full_name": user["first_name"] + " " + user["last_name"],
        }

    return {
        "id": uid,
        "first_name": user["first_name"],
        "last_name": user["last_name"],
        "email": user["email"],
    }