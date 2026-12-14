from datetime import datetime, timedelta, timezone
from functools import wraps
import os
import time
import uuid

from flask import Flask, g, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Integer,
    String,
    UniqueConstraint,
    create_engine,
    func,
)
from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker

Base = declarative_base()

CARRIERS = {
    "ghn": {"name": "Giao Hang Nhanh", "sla_days": 2},
    "ghtk": {"name": "Giao Hang Tiet Kiem", "sla_days": 2},
    "viettel_post": {"name": "Viettel Post", "sla_days": 3},
    "jnt": {"name": "J&T Express", "sla_days": 3},
    "spx": {"name": "SPX Express", "sla_days": 2},
}

DEFAULT_API_KEYS = {
    "sp_test_free_001": {"customer_id": "org_free_demo", "tier": "free"},
    "sp_test_pro_001": {"customer_id": "org_pro_demo", "tier": "pro"},
    "sp_admin_001": {"customer_id": "admin", "tier": "admin"},
}


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Shipment(Base):
    __tablename__ = "shipments"
    __table_args__ = (
        UniqueConstraint("customer_id", "carrier", "tracking_number", name="uq_tenant_tracking"),
    )

    id = Column(String(32), primary_key=True)
    customer_id = Column(String(64), nullable=False, index=True)
    tracking_number = Column(String(64), nullable=False)
    carrier = Column(String(32), nullable=False, index=True)
    destination_city = Column(String(64), nullable=False)
    order_ref = Column(String(64), nullable=True)
    status = Column(String(32), nullable=False, default="label_created", index=True)
    eta_date = Column(String(16), nullable=False)
    created_at = Column(DateTime, default=_utcnow, nullable=False)

    def to_dict(self, include_checkpoints=False):
        data = {
            "id": self.id,
            "tracking_number": self.tracking_number,
            "carrier": self.carrier,
            "carrier_name": CARRIERS[self.carrier]["name"],
            "destination_city": self.destination_city,
            "order_ref": self.order_ref,
            "status": self.status,
            "eta_date": self.eta_date,
            "created_at": self.created_at.isoformat() + "Z",
        }
        if include_checkpoints:
            data["checkpoints"] = [
                {
                    "status": self.status,
                    "location": self.destination_city,
                    "description": f"Shipment registered with {CARRIERS[self.carrier]['name']}",
                    "timestamp": self.created_at.isoformat() + "Z",
                }
            ]
        return data


class ApiEvent(Base):
    __tablename__ = "api_events"

    id = Column(Integer, primary_key=True)
    customer_id = Column(String(64), nullable=False, index=True)
    method = Column(String(10), nullable=False)
    endpoint = Column(String(128), nullable=False, index=True)
    status = Column(Integer, nullable=False, index=True)
    latency_ms = Column(Float, nullable=False)
    created_at = Column(DateTime, default=_utcnow, nullable=False, index=True)


def create_app(db_url=None, rate_limit=None, api_keys=None):
    app = Flask(__name__)
    keys = api_keys or DEFAULT_API_KEYS
    limit_rule = rate_limit or os.environ.get("RATE_LIMIT", "30 per minute")
    url = db_url or os.environ.get("DATABASE_URL", "sqlite:///shippulse.db")

    engine = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    db = scoped_session(sessionmaker(bind=engine))

    def _rate_limit_key():
        api_key = request.headers.get("X-API-Key", "")
        if api_key in keys:
            return f"key:{keys[api_key]['customer_id']}"
        return f"ip:{get_remote_address()}"

    limiter = Limiter(
        key_func=_rate_limit_key,
        app=app,
        storage_uri="memory://",
        headers_enabled=True,
    )
    api_limit = limiter.shared_limit(limit_rule, scope="shippulse_api")

    @app.before_request
    def _start_timer():
        g.t0 = time.perf_counter()
        g.customer_id = "anon"

    @app.after_request
    def _record_analytics(response):
        if request.path.startswith(("/health", "/api/v1/admin")):
            return response
        db.add(ApiEvent(
            customer_id=getattr(g, "customer_id", "anon"),
            method=request.method,
            endpoint=request.endpoint or "unknown",
            status=response.status_code,
            latency_ms=round((time.perf_counter() - g.t0) * 1000, 3),
        ))
        db.commit()
        return response

    @app.teardown_appcontext
    def _close_session(exc=None):
        db.remove()

    @app.errorhandler(429)
    def _handle_429(err):
        return jsonify({
            "error": {
                "code": "rate_limit_exceeded",
                "message": f"Rate limit exceeded ({err.description}). Retry later.",
            }
        }), 429

    def require_api_key(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            key = request.headers.get("X-API-Key", "")
            principal = keys.get(key)
            if principal is None:
                return jsonify({
                    "error": {
                        "code": "unauthorized",
                        "message": "Missing or invalid X-API-Key header",
                    }
                }), 401
            g.customer_id = principal["customer_id"]
            g.tier = principal["tier"]
            return f(*args, **kwargs)
        return wrapper

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.post("/api/v1/shipments")
    @require_api_key
    @api_limit
    def create_shipment():
        body = request.get_json(silent=True) or {}
        tracking = str(body.get("tracking_number", "")).strip()
        carrier = str(body.get("carrier", "")).strip().lower()
        city = str(body.get("destination_city", "")).strip()
        order_ref = body.get("order_ref")

        if not tracking or len(tracking) > 64:
            return jsonify({"error": {"code": "invalid_tracking_number", "message": "tracking_number is required (1-64 chars)"}}), 400
        if carrier not in CARRIERS:
            return jsonify({"error": {"code": "unsupported_carrier", "message": f"carrier must be one of {sorted(CARRIERS)}"}}), 400
        if not city or len(city) > 64:
            return jsonify({"error": {"code": "invalid_destination", "message": "destination_city is required (1-64 chars)"}}), 400

        exists = db.query(Shipment).filter_by(
            customer_id=g.customer_id, carrier=carrier, tracking_number=tracking
        ).first()
        if exists:
            return jsonify({"error": {"code": "duplicate_shipment", "message": "Shipment already tracked"}}), 409

        now = _utcnow()
        eta = (now + timedelta(days=CARRIERS[carrier]["sla_days"])).strftime("%Y-%m-%d")
        shipment = Shipment(
            id=f"shp_{uuid.uuid4().hex[:10]}",
            customer_id=g.customer_id,
            tracking_number=tracking,
            carrier=carrier,
            destination_city=city,
            order_ref=str(order_ref)[:64] if order_ref else None,
            status="label_created",
            eta_date=eta,
            created_at=now,
        )
        db.add(shipment)
        db.commit()
        return jsonify(shipment.to_dict(include_checkpoints=True)), 201

    @app.get("/api/v1/shipments")
    @require_api_key
    @api_limit
    def list_shipments():
        q = db.query(Shipment).filter_by(customer_id=g.customer_id)
        carrier = request.args.get("carrier")
        status = request.args.get("status")
        if carrier:
            q = q.filter_by(carrier=carrier.lower())
        if status:
            q = q.filter_by(status=status)
        rows = q.order_by(Shipment.created_at.desc()).all()
        return jsonify({"data": [s.to_dict() for s in rows], "count": len(rows)})

    @app.get("/api/v1/shipments/<shipment_id>")
    @require_api_key
    @api_limit
    def get_shipment(shipment_id):
        shipment = db.query(Shipment).filter_by(
            id=shipment_id, customer_id=g.customer_id
        ).first()
        if shipment is None:
            return jsonify({"error": {"code": "not_found", "message": f"Shipment {shipment_id} not found"}}), 404
        return jsonify(shipment.to_dict(include_checkpoints=True))

    @app.get("/api/v1/admin/metrics")
    @require_api_key
    def admin_metrics():
        if g.tier != "admin":
            return jsonify({"error": {"code": "forbidden", "message": "Admin API key required"}}), 403
        now = _utcnow()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        since_30d = now - timedelta(days=30)

        today_calls = db.query(func.count(ApiEvent.id)).filter(
            ApiEvent.created_at >= today_start
        ).scalar() or 0
        mau = db.query(func.count(func.distinct(ApiEvent.customer_id))).filter(
            ApiEvent.created_at >= since_30d,
            ApiEvent.customer_id != "anon",
        ).scalar() or 0
        avg_latency = db.query(func.avg(ApiEvent.latency_ms)).filter(
            ApiEvent.created_at >= today_start
        ).scalar() or 0.0
        err_5xx = db.query(func.count(ApiEvent.id)).filter(
            ApiEvent.created_at >= today_start,
            ApiEvent.status >= 500,
        ).scalar() or 0
        endpoint_rows = db.query(ApiEvent.endpoint, func.count(ApiEvent.id)).filter(
            ApiEvent.created_at >= today_start
        ).group_by(ApiEvent.endpoint).all()

        return jsonify({
            "today_calls": today_calls,
            "api_mau_30d": mau,
            "avg_latency_ms": round(avg_latency, 2),
            "error_5xx_rate": round(err_5xx / today_calls, 4) if today_calls else 0.0,
            "by_endpoint": {ep: cnt for ep, cnt in endpoint_rows},
        })

    app.db_session = db
    app.db_engine = engine
    return app


if __name__ == "__main__":
    create_app().run(port=5000)
