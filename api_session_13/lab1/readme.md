# Lab 1 B13 — Pricing & Usage Endpoint

## Kết quả

### Pytest — 3 passed

![Kết quả chạy pytest -q tests/](images/lab1-pytest.png)

### GET /api/v1/pricing — HTTP 200 (cache 60s + X-Pricing-Version)

![Kết quả GET /api/v1/pricing với X-Pricing-Version và Cache-Control 60s](images/lab1-pricing.png)

### GET /api/v1/usage/c2?tier=free — HTTP 200 (không cache)

![Kết quả tính overage cost_usd và Cache-Control no-store](images/lab1-usage.png)
