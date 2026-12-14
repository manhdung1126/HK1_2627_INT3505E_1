from unittest.mock import Mock
import pytest
from uetshop_sdk import APIError, UetShopClient, UsageInfo


def _resp(status_code, payload=None, text=""):
    r = Mock()
    r.status_code = status_code
    r.ok = 200 <= status_code < 300
    r.text = text
    r.json.return_value = payload if payload is not None else {}
    return r


def test_invalid_key_prefix_raises():
    with pytest.raises(ValueError):
        UetShopClient(api_key="bad_key")


def test_pricing_and_usage_typed(monkeypatch):
    client = UetShopClient(api_key="sk_test_123", base="http://api.local")
    mock_req = Mock(side_effect=[
        _resp(200, {"v": "2026-08-31", "tiers": {"free": [10000, 0.5]}}),
        _resp(200, {"cid": "c1", "calls": 500, "cost_usd": 0.0, "v": "2026-08-31"}),
    ])
    monkeypatch.setattr(client.session, "request", mock_req)

    assert client.pricing()["v"] == "2026-08-31"
    usage = client.usage("c1", tier="free")
    assert isinstance(usage, UsageInfo)
    assert usage.cost_usd == 0.0
    assert client.session.headers["Authorization"] == "Bearer sk_test_123"


def test_retry_on_429_and_500(monkeypatch):
    sleeps = []
    monkeypatch.setattr("uetshop_sdk.client.time.sleep", sleeps.append)
    client = UetShopClient(api_key="sk_live_abc", retries=3)
    mock_req = Mock(side_effect=[
        _resp(429, {"error": {"code": "rate_limit"}}),
        _resp(503, {"error": {"code": "unavailable"}}),
        _resp(200, {"v": "2026-08-31", "tiers": {}}),
    ])
    monkeypatch.setattr(client.session, "request", mock_req)

    res = client.pricing()
    assert res["v"] == "2026-08-31"
    assert mock_req.call_count == 3
    assert sleeps == [1, 2]


def test_no_retry_on_4xx_error(monkeypatch):
    sleeps = []
    monkeypatch.setattr("uetshop_sdk.client.time.sleep", sleeps.append)
    client = UetShopClient(api_key="sk_test_123", retries=3)
    mock_req = Mock(return_value=_resp(
        402, {"error": {"code": "card_declined", "message": "declined"}}
    ))
    monkeypatch.setattr(client.session, "request", mock_req)

    with pytest.raises(APIError) as exc:
        client.pricing()
    assert exc.value.code == "card_declined"
    assert exc.value.status == 402
    assert mock_req.call_count == 1
    assert sleeps == []


def test_max_retries_exhausted(monkeypatch):
    monkeypatch.setattr("uetshop_sdk.client.time.sleep", lambda _: None)
    client = UetShopClient(api_key="sk_test_123", retries=2)
    monkeypatch.setattr(client.session, "request", Mock(return_value=_resp(500)))

    with pytest.raises(APIError) as exc:
        client.pricing()
    assert exc.value.code == "max_retries"
