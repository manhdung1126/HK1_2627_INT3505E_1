import pytest
from analytics import ApiEvent
from app import create_app


@pytest.fixture
def test_app(tmp_path):
    db_file = tmp_path / "test_analytics.db"
    flask_app = create_app(f"sqlite:///{db_file}")
    flask_app.config["TESTING"] = True
    yield flask_app
    flask_app.db_session.remove()
    flask_app.db_engine.dispose()


def test_middleware_logs_calls_latency_and_mau(test_app):
    client = test_app.test_client()
    assert client.get("/api/v1/pricing", headers={"X-Customer-Id": "cust_a"}).status_code == 200
    assert client.get("/api/v1/pricing", headers={"X-Customer-Id": "cust_a"}).status_code == 200
    assert client.get("/api/v1/pricing", headers={"X-Customer-Id": "cust_b"}).status_code == 200
    assert client.get("/api/v1/pricing").status_code == 200  # defaults to "anon"

    res = client.get("/api/v1/admin/metrics")
    assert res.status_code == 200
    assert res.json == {"today_calls": 4, "api_mau_30d": 3}

    events = test_app.db_session.query(ApiEvent).all()
    assert len(events) == 4
    assert all(e.latency_ms >= 0 and e.status == 200 and e.endpoint == "pricing" for e in events)


def test_skips_health_and_admin_endpoints(test_app):
    client = test_app.test_client()
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/admin/metrics").json == {"today_calls": 0, "api_mau_30d": 0}
    assert client.get("/api/v1/admin/metrics").json == {"today_calls": 0, "api_mau_30d": 0}
