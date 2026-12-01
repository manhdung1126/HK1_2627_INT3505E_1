# Lab 3 B10 — RED Metrics

## Kết quả

### POST /orders — HTTP 201

![POST /orders trả id 42](images/lab3-orders.png)

### GET /health — HTTP 200

![GET /health trả ok](images/lab3-health.png)

### GET /metrics — HTTP 200

![Bộ đếm request và số mẫu latency theo endpoint](images/lab3-metrics.png)

### Prometheus — Flask và Redis đều UP

![Hai đích scrape trong Prometheus](images/lab3-targets.jpg)

### Grafana — Rate, Error và Duration p95

![Dashboard RED với dữ liệu chạy thử](images/lab3-grafana.jpg)

### Prometheus — Rule ApiP95High

![Rule p95 vượt 1 giây liên tục 5 phút đang inactive](images/lab3-alert.jpg)

## Bài tập về nhà 3

### Grafana — Rate, Error, Duration p95 và Duration p99

![Dashboard Grafana gồm bốn panel RED với dữ liệu Prometheus](images/btvn3-grafana-red.png)
