# analytics.py — gắn vào Flask app
# bằng install_analytics(app, db)
from datetime import datetime, timedelta, timezone
import time
from flask import g, request
from sqlalchemy import Column, DateTime, Float, Integer, String, func
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ApiEvent(Base):
    __tablename__ = "api_events"
    id = Column(Integer, primary_key=True)
    customer_id = Column(String(64), index=True)
    endpoint = Column(String(128), index=True)
    status = Column(Integer, index=True)
    latency_ms = Column(Float)
    created_at = Column(DateTime, default=_utcnow, index=True)


def install_analytics(app, db):
    @app.before_request
    def _t0():
        g.t0 = time.perf_counter()

    @app.after_request
    def _log(response):
        if request.path.startswith(("/admin", "/health", "/api/v1/admin")):
            return response
        db.add(ApiEvent(
            customer_id=request.headers.get("X-Customer-Id", "anon"),
            endpoint=request.endpoint or "?",
            status=response.status_code,
            latency_ms=(time.perf_counter() - g.t0) * 1000))
        db.commit()  # production: Celery / RQ
        return response

    @app.get("/api/v1/admin/metrics")
    def _metrics():
        now = _utcnow()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        since_30d = now - timedelta(days=30)
        today = db.query(func.count(ApiEvent.id)).filter(
            ApiEvent.created_at >= today_start).scalar()
        mau = db.query(func.count(
            func.distinct(ApiEvent.customer_id))).filter(
            ApiEvent.created_at >= since_30d).scalar()
        return {"today_calls": today, "api_mau_30d": mau}
