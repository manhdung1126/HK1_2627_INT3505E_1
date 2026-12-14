import pytest
from app import ApiEvent, create_app

FREE_KEY = {"X-API-Key": "sp_test_free_001"}
PRO_KEY = {"X-API-Key": "sp_test_pro_001"}
ADMIN_KEY = {"X-API-Key": "sp_admin_001"}


@pytest.fixture
def client(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'test.db'}"
    app = create_app(db_url=db_url, rate_limit="20 per minute")
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c
    app.db_session.remove()
    app.db_engine.dispose()


@pytest.fixture
def tight_client(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'limit.db'}"
    app = create_app(db_url=db_url, rate_limit="2 per minute")
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c
    app.db_session.remove()
    app.db_engine.dispose()


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json == {"status": "ok"}


def test_auth_missing_key_401(client):
    r = client.get("/api/v1/shipments")
    assert r.status_code == 401
    assert r.json["error"]["code"] == "unauthorized"


def test_auth_invalid_key_401(client):
    r = client.get("/api/v1/shipments", headers={"X-API-Key": "wrong_key"})
    assert r.status_code == 401
    assert r.json["error"]["code"] == "unauthorized"


def test_create_shipment_201(client):
    payload = {
        "tracking_number": "GHN998811",
        "carrier": "ghn",
        "destination_city": "Ha Noi",
        "order_ref": "ORD-1001",
    }
    r = client.post("/api/v1/shipments", json=payload, headers=FREE_KEY)
    assert r.status_code == 201
    body = r.json
    assert body["id"].startswith("shp_")
    assert body["carrier"] == "ghn"
    assert body["status"] == "label_created"
    assert len(body["checkpoints"]) == 1
    assert "X-RateLimit-Remaining" in r.headers


def test_create_shipment_invalid_carrier_400(client):
    r = client.post(
        "/api/v1/shipments",
        json={"tracking_number": "X1", "carrier": "unknown", "destination_city": "HCM"},
        headers=FREE_KEY,
    )
    assert r.status_code == 400
    assert r.json["error"]["code"] == "unsupported_carrier"


def test_create_shipment_duplicate_409(client):
    payload = {"tracking_number": "GHTK001", "carrier": "ghtk", "destination_city": "Da Nang"}
    assert client.post("/api/v1/shipments", json=payload, headers=FREE_KEY).status_code == 201
    dup = client.post("/api/v1/shipments", json=payload, headers=FREE_KEY)
    assert dup.status_code == 409
    assert dup.json["error"]["code"] == "duplicate_shipment"


def test_list_shipments_and_filter_200(client):
    client.post(
        "/api/v1/shipments",
        json={"tracking_number": "GHN01", "carrier": "ghn", "destination_city": "Ha Noi"},
        headers=FREE_KEY,
    )
    client.post(
        "/api/v1/shipments",
        json={"tracking_number": "VTP01", "carrier": "viettel_post", "destination_city": "HCM"},
        headers=FREE_KEY,
    )
    all_res = client.get("/api/v1/shipments", headers=FREE_KEY)
    assert all_res.status_code == 200
    assert all_res.json["count"] == 2

    filtered = client.get("/api/v1/shipments?carrier=ghn", headers=FREE_KEY)
    assert filtered.status_code == 200
    assert filtered.json["count"] == 1
    assert filtered.json["data"][0]["tracking_number"] == "GHN01"


def test_get_shipment_by_id_200_and_404(client):
    created = client.post(
        "/api/v1/shipments",
        json={"tracking_number": "SPX777", "carrier": "spx", "destination_city": "Can Tho"},
        headers=FREE_KEY,
    ).json
    found = client.get(f"/api/v1/shipments/{created['id']}", headers=FREE_KEY)
    assert found.status_code == 200
    assert found.json["tracking_number"] == "SPX777"
    assert len(found.json["checkpoints"]) == 1

    # Different tenant cannot read another tenant's shipment
    other_tenant = client.get(f"/api/v1/shipments/{created['id']}", headers=PRO_KEY)
    assert other_tenant.status_code == 404

    missing = client.get("/api/v1/shipments/shp_missing", headers=FREE_KEY)
    assert missing.status_code == 404


def test_rate_limit_header_and_429(tight_client):
    r1 = tight_client.get("/api/v1/shipments", headers=FREE_KEY)
    assert r1.status_code == 200
    assert int(r1.headers["X-RateLimit-Remaining"]) == 1

    r2 = tight_client.get("/api/v1/shipments", headers=FREE_KEY)
    assert r2.status_code == 200
    assert int(r2.headers["X-RateLimit-Remaining"]) == 0

    r3 = tight_client.get("/api/v1/shipments", headers=FREE_KEY)
    assert r3.status_code == 429
    assert r3.json["error"]["code"] == "rate_limit_exceeded"


def test_analytics_middleware_records_metrics(tmp_path):
    app = create_app(db_url=f"sqlite:///{tmp_path / 'metrics.db'}", rate_limit="20 per minute")
    app.config["TESTING"] = True
    try:
        with app.test_client() as c:
            c.get("/health")  # skipped
            c.get("/api/v1/shipments", headers=FREE_KEY)
            c.post(
                "/api/v1/shipments",
                json={"tracking_number": "JNT555", "carrier": "jnt", "destination_city": "Hai Phong"},
                headers=PRO_KEY,
            )
            assert c.get("/api/v1/admin/metrics", headers=FREE_KEY).status_code == 403
            metrics = c.get("/api/v1/admin/metrics", headers=ADMIN_KEY)
            assert metrics.status_code == 200
            body = metrics.json
            assert body["today_calls"] == 2
            assert body["api_mau_30d"] == 2
            assert body["error_5xx_rate"] == 0.0
            assert body["by_endpoint"]["list_shipments"] == 1
            assert body["by_endpoint"]["create_shipment"] == 1
            assert app.db_session.query(ApiEvent).count() == 2
    finally:
        app.db_session.remove()
        app.db_engine.dispose()
