# ShipPulse API — BTVN Buổi 13 (Flask MVP + Business Plan)

- **Business Plan (PDF, 5 trang):** [`business_plan.pdf`](business_plan.pdf)
- **Chạy local:** `pip install -r requirements.txt && FLASK_APP=app.py flask run --port 5015`
- **Demo API keys:** `sp_test_free_001` (org free), `sp_test_pro_001` (org pro), `sp_admin_001` (admin metrics)

## Ví dụ `curl` & Expected Response

```bash
# 1. Tạo vận đơn (POST -> 201 + header X-RateLimit-Remaining)
curl -i -X POST http://localhost:5015/api/v1/shipments \
  -H "X-API-Key: sp_test_free_001" -H "Content-Type: application/json" \
  -d '{"tracking_number":"GHN998811","carrier":"ghn","destination_city":"Ha Noi","order_ref":"ORD-1001"}'
# Expected 201: {"id":"shp_...","tracking_number":"GHN998811","carrier":"ghn","status":"label_created","eta_date":"YYYY-MM-DD","checkpoints":[...]}

# 2. Danh sách vận đơn (GET list -> 200)
curl -s -H "X-API-Key: sp_test_free_001" "http://localhost:5015/api/v1/shipments?carrier=ghn"
# Expected 200: {"count":1,"data":[{"id":"shp_...","carrier":"ghn","tracking_number":"GHN998811",...}]}

# 3. Chi tiết vận đơn (GET by-id -> 200 / 404)
curl -s -H "X-API-Key: sp_test_free_001" http://localhost:5015/api/v1/shipments/<shipment_id>
# Expected 200: {"id":"shp_...","checkpoints":[{"status":"label_created",...}],...}

# 4. Metrics vận hành từ SQLite analytics middleware (Admin -> 200)
curl -s -H "X-API-Key: sp_admin_001" http://localhost:5015/api/v1/admin/metrics
# Expected 200: {"today_calls":4,"api_mau_30d":1,"avg_latency_ms":1.75,"error_5xx_rate":0.0,"by_endpoint":{...}}
```

## Kết quả chạy test

### Pytest — 10 passed (auth 401, validation 400/409, CRUD, rate-limit 429, SQLite analytics)

![Kết quả chạy pytest -v tests/](images/btvn-pytest.png)

### POST /api/v1/shipments — HTTP 201 & `X-RateLimit-Remaining`

![Kết quả tạo vận đơn và header X-RateLimit-Remaining](images/btvn-create.png)

### Vượt rate limit — HTTP 429

![Kết quả vượt rate limit trả HTTP 429](images/btvn-ratelimit.png)

### GET /api/v1/admin/metrics — HTTP 200

![Kết quả analytics metrics từ SQLite](images/btvn-metrics.png)
