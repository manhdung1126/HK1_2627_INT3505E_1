# app.py — cache + version header
from flask import Flask, abort, jsonify, request

VERSION = "2026-08-31"  # bump để invalidate cache
# (quota, USD/1k calls over)
T = {
    "free": (10_000, 0.50),
    "pro": (1_000_000, 0.30),
    "ent": (None, 0.10),
}
CALL_COUNTS = {"c1": 500, "c2": 15_000}

app = Flask(__name__)


def _call_count(cid):
    return CALL_COUNTS.get(cid, 0)


@app.get("/api/v1/pricing")  # CDN cache 60s
def get_pricing():
    r = jsonify({"v": VERSION, "tiers": T})
    r.headers["X-Pricing-Version"] = VERSION
    # client tự check
    r.headers["Cache-Control"] = "public, max-age=60"
    return r


@app.get("/api/v1/usage/<cid>")  # KHÔNG cache
def get_usage(cid):
    info = T.get(request.args.get("tier", "free"))
    if info is None:
        abort(400)
    q, rate = info
    calls = _call_count(cid)  # từ Redis / DB
    billable = 0 if q is None else max(0, calls - q)
    r = jsonify({
        "cid": cid,
        "calls": calls,
        "cost_usd": round(billable / 1000 * rate, 4),
        "v": VERSION,
    })
    r.headers["Cache-Control"] = "no-store"
    return r


if __name__ == "__main__":
    app.run(port=5000)
