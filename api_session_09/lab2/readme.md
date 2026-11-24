# Lab 2 B9 — Header Versioning

### Phiên bản hợp lệ — HTTP 200

V1 trả `full_name`. V2 và phiên bản `2024-06-20` trả `first_name`, `last_name` và `email`. Khi không gửi header, API trả dữ liệu v2.

![Kết quả HTTP 200 của các phiên bản](images/lab2-success.jpg)

### Phiên bản không hỗ trợ và user không tồn tại

Gửi version `99` trả HTTP 400. Gọi user ID `999` trả HTTP 404.

![Kết quả HTTP 400 và 404](images/lab2-errors.jpg)
