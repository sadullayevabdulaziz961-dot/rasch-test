import hashlib, hmac
from urllib.parse import parse_qsl
from datetime import datetime, timezone

def verify_init_data(init_data: str, bot_token: str, max_age_seconds: int = 86400):
    if not init_data or not bot_token: return None
    data = dict(parse_qsl(init_data, keep_blank_values=True))
    received = data.pop('hash', None)
    if not received: return None
    auth_date = data.get('auth_date')
    try:
        if abs(datetime.now(timezone.utc).timestamp() - int(auth_date)) > max_age_seconds: return None
    except (TypeError, ValueError): return None
    check = '\n'.join(f'{k}={v}' for k,v in sorted(data.items()))
    secret = hmac.new(b'WebAppData', bot_token.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received): return None
    import json
    try: return json.loads(data.get('user','{}'))
    except Exception: return None
