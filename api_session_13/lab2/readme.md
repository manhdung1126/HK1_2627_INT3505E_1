# Lab 2 B13 — UetShop Python SDK (`uetshop-sdk`)

## Cài đặt & gọi nhanh

```bash
pip install .
```

```python
from uetshop_sdk import UetShopClient

c = UetShopClient(api_key="sk_test_demo", base="http://localhost:5013")
print(c.pricing())
print(c.usage("c2", tier="free"))
```

## Kết quả

### Cài đặt package bằng pip

![Kết quả pip install uetshop-sdk](images/lab2-pip-install.png)

### Pytest — 5 passed (wrapper, retry 429/5xx, không retry 4xx, typed dataclass)

![Kết quả chạy pytest -q tests/](images/lab2-pytest.png)

### Gọi thật sang Flask API Lab 1 qua `UetShopClient`

![Kết quả gọi pricing và usage bằng UetShopClient](images/lab2-call.png)
