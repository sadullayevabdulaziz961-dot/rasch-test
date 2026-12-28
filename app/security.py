import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl


def verify_init_data_diagnostic(init_data: str, bot_token: str, max_age_seconds: int = 86400):
    if not init_data:
        return None, "empty_init_data"
    if not bot_token:
        return None, "missing_bot_token"
    data = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = data.pop("hash", None)
    if not received_hash:
        return None, "missing_hash"
    try:
        auth_date = int(data.get("auth_date", ""))
    except (TypeError, ValueError):
        return None, "invalid_auth_date"
    now = int(time.time())
    if auth_date > now + 30:
        return None, "auth_date_in_future"
    if now - auth_date > max_age_seconds:
        return None, "auth_data_expired"
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(data.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    calculated_hash = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated_hash, received_hash):
        return None, "hash_mismatch"
    try:
        user = json.loads(data.get("user", "{}"))
    except (TypeError, ValueError):
        return None, "invalid_user_json"
    if not isinstance(user, dict) or not user.get("id"):
        return None, "missing_user_id"
    return user, "ok"


def verify_init_data(init_data: str, bot_token: str, max_age_seconds: int = 86400):
    user, _ = verify_init_data_diagnostic(init_data, bot_token, max_age_seconds)
    return user
