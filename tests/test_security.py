import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

from app.security import verify_init_data


def make_init_data(token, auth_date=None):
    fields = {
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
        "query_id": "AAExampleQueryId",
        "user": json.dumps({"id": 123456, "first_name": "Test"}),
    }
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def test_valid_telegram_init_data_is_accepted():
    token = "123456:TEST_TOKEN"
    payload = make_init_data(token)
    assert verify_init_data(payload, token)["id"] == 123456


def test_tampered_telegram_init_data_is_rejected():
    token = "123456:TEST_TOKEN"
    payload = make_init_data(token).replace("Test", "Other")
    assert verify_init_data(payload, token) is None


def test_future_auth_date_is_rejected():
    token = "123456:TEST_TOKEN"
    payload = make_init_data(token, int(time.time()) + 120)
    assert verify_init_data(payload, token) is None


def test_expired_auth_date_is_rejected():
    token = "123456:TEST_TOKEN"
    payload = make_init_data(token, int(time.time()) - 90000)
    assert verify_init_data(payload, token) is None
