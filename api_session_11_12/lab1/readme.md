# Lab 1 B11–12 — Webhook thanh toán

## Kết quả

### Gửi lại cùng event ID — HTTP 500 → 200

![Sender gửi lại evt_001 và receiver ghi đúng một biên nhận](images/webhook-retry.png)

### Thiếu chữ ký — HTTP 401

![Receiver từ chối webhook thiếu chữ ký](images/webhook-signature.png)
