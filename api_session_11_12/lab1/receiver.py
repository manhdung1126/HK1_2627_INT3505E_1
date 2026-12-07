from contextlib import closing
from datetime import datetime
import hmac
import os
from pathlib import Path
import re
import sqlite3

from flask import Flask, jsonify, request


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096
secret = os.environ["WEBHOOK_SECRET"].encode()
if not secret:
    raise ValueError("WEBHOOK_SECRET is empty")

db_path = Path(__file__).with_name("receipts.db")
with closing(sqlite3.connect(db_path)) as db, db:
    db.execute("""
        CREATE TABLE IF NOT EXISTS receipts (
            event_id TEXT PRIMARY KEY,
            payment_id TEXT NOT NULL,
            amount INTEGER NOT NULL,
            currency TEXT NOT NULL
        )
    """)


@app.post("/webhooks/payments")
def receive_payment():
    body = request.get_data()
    signature = request.headers.get("X-Webhook-Signature", "").encode()
    expected = b"sha256=" + hmac.digest(secret, body, "sha256").hex().encode()
    if not hmac.compare_digest(signature, expected):
        return jsonify(error="invalid_signature"), 401

    event = request.get_json(silent=True)
    if not isinstance(event, dict) or event.get("type") != "payment.paid":
        return jsonify(error="invalid_event"), 400

    event_id = event.get("id")
    data = event.get("data")
    if (not isinstance(event_id, str)
            or not re.fullmatch(r"evt_[A-Za-z0-9_-]{1,64}", event_id)
            or not isinstance(data, dict)):
        return jsonify(error="invalid_event"), 400

    try:
        occurred_at = datetime.fromisoformat(event.get("occurred_at"))
    except (TypeError, ValueError):
        return jsonify(error="invalid_event"), 400

    payment_id = data.get("payment_id")
    amount = data.get("amount")
    currency = data.get("currency")
    if (occurred_at.tzinfo is None or data.get("status") != "paid"
            or not isinstance(payment_id, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", payment_id)
            or type(amount) is not int or not 0 < amount <= 2**63 - 1
            or not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency)):
        return jsonify(error="invalid_event"), 400

    with closing(sqlite3.connect(db_path)) as db, db:
        inserted = db.execute("""
            INSERT INTO receipts (event_id, payment_id, amount, currency)
            VALUES (?, ?, ?, ?) ON CONFLICT(event_id) DO NOTHING
        """, (event_id, payment_id, amount, currency)).rowcount
        count = db.execute(
            "SELECT COUNT(*) FROM receipts WHERE event_id = ?", (event_id,)
        ).fetchone()[0]

    if inserted and os.environ.get("DEMO_FAIL_FIRST") == "1":
        return jsonify(event_id=event_id, error="simulated_failure", processed_count=count), 500
    return jsonify(event_id=event_id, status="processed" if inserted else "duplicate",
                   processed_count=count)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)
