from contextlib import closing
from http.client import HTTPConnection, HTTPException
import hmac
import os
from pathlib import Path
from time import sleep


def main():
    secret = os.environ["WEBHOOK_SECRET"].encode()
    if not secret:
        raise ValueError("WEBHOOK_SECRET is empty")

    body = Path(__file__).with_name("payment.paid.json").read_bytes()
    headers = {
        "Content-Type": "application/json",
        "X-Webhook-Signature": "sha256=" + hmac.digest(secret, body, "sha256").hex(),
    }

    for attempt in range(1, 4):
        try:
            with closing(HTTPConnection("127.0.0.1", 5050, timeout=2)) as conn:
                conn.request("POST", "/webhooks/payments", body, headers)
                response = conn.getresponse()
                status = response.status
                result = response.read().decode()
        except (OSError, HTTPException) as error:
            print(f"Attempt {attempt}: {error}", flush=True)
        else:
            print(f"Attempt {attempt}: HTTP {status} {result.strip()}", flush=True)
            if 200 <= status < 300:
                return 0
            if status != 500:
                return 1

        if attempt < 3:
            delay = 2 ** (attempt - 1)
            print(f"Retry in {delay}s", flush=True)
            sleep(delay)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
