# Lab 3 B13 — Middleware Flask đo calls, latency và MAU

## Kết quả

### Pytest — 2 passed

![Kết quả chạy pytest -q tests/](images/lab3-pytest.png)

### GET /api/v1/admin/metrics — HTTP 200

Gọi 3 request tới `/api/v1/pricing` từ 2 khách hàng (`cust_1`, `cust_2`) và 1 request `/health` (được bỏ qua).

![Kết quả endpoint /api/v1/admin/metrics trả today_calls và api_mau_30d](images/lab3-metrics.png)
