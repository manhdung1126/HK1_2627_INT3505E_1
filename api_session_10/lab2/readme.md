# Lab 2 B10 — Bảo vệ Flask API

## Kết quả

### JWT hợp lệ và security headers — HTTP 201

![JWT hợp lệ, tạo item và trả các security headers](images/lab2-valid.png)

### Thiếu JWT — HTTP 401

![Thiếu JWT](images/lab2-missing.png)

### JWT sai — HTTP 401

![JWT sai](images/lab2-invalid.png)

### JWT hết hạn — HTTP 401

![JWT hết hạn](images/lab2-expired.png)

### Tên rỗng — HTTP 400

![Tên không hợp lệ](images/lab2-invalid-input.png)

### Request thứ 11 cùng user trong một phút — HTTP 429

![Vượt giới hạn 10 request mỗi phút](images/lab2-rate-limit.png)
