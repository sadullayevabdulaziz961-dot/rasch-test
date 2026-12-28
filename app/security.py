import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl


def verify_init_data(init_data: str, bot_token: str, max_age_seconds: int = 86400):
    if not init_data or not bot_token:
        return None
    data = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = data.pop("hash", None)
    if not received_hash:
        return None

    try:
        auth_date = int(data.get("auth_date", ""))
    except (TypeError, ValueError):
        return None

    now = int(time.time())
    if auth_date > now + 30 or now - auth_date > max_age_seconds:
        return None

    check_string = "\n".join(f"{key}={value}" for key, value in sorted(data.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    calculated_hash = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated_hash, received_hash):
        return None

    try:
        user = json.loads(data.get("user", "{}"))
    except (TypeError, ValueError):
        return None
    return user if isinstance(user, dict) and user.get("id") else None
