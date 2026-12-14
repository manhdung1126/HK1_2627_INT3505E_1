# uetshop_sdk/client.py — retry 429 / 5xx
from dataclasses import dataclass
import time
import requests


class APIError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(f"{status} {code}: {message}")
        self.code, self.status = code, status


@dataclass
class UsageInfo:
    cid: str
    calls: int
    cost_usd: float
    v: str


class UetShopClient:
    def __init__(self, api_key,
                 base="http://localhost:5000",
                 retries=3, timeout=10):
        if not api_key.startswith((
            "sk_live_", "sk_test_")):
            raise ValueError(
                "key phải sk_test_ hoặc sk_live_")
        self.session = requests.Session()
        self.session.headers["Authorization"] = (
            f"Bearer {api_key}")
        self.base = base.rstrip("/")
        self.retries, self.timeout = retries, timeout

    def pricing(self) -> dict:
        return self._request("GET", "/api/v1/pricing")

    def usage(self, cid: str, tier: str = "free") -> UsageInfo:
        data = self._request("GET", f"/api/v1/usage/{cid}", params={"tier": tier})
        return UsageInfo(**data)

    def _request(self, method, path, **kw):
        for i in range(self.retries):
            r = self.session.request(
                method, f"{self.base}{path}",
                timeout=self.timeout, **kw)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 ** i)
                continue  # exp backoff
            if r.ok:
                return r.json()
            try:
                body = r.json()
            except ValueError:
                body = {}
            err = body.get("error", {}) if isinstance(body, dict) else {}
            raise APIError(
                err.get("code", "?"),
                err.get("message", r.text),
                r.status_code)
        raise APIError("max_retries", "exhausted")
