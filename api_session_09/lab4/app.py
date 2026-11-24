from flask import Flask, request, jsonify
from gateway import dispatch
app = Flask(__name__)

@app.route("/orders", methods=["POST"])
def create_order():
    body = request.get_json()
    acct = body.get("account_id") if isinstance(body, dict) else None
    if not isinstance(acct, str) or not acct.strip():
        return jsonify(error="account_id must be a non-empty string"), 400

    which, result = dispatch(body)
    resp = jsonify(result)
    resp.headers["X-Order-Handler"] = which
    return resp, (201 if which == "v2" else 200)
