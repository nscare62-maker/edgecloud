"""
Security utilities for Vortex Edge:
- Constant-time API key and per-device key verification
- HMAC-SHA256 signed HttpOnly session cookies for dashboard & WebSocket auth
- Thread-safe sliding-window rate limiter
- Input / environment sanitization helpers
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional
from urllib.parse import urlparse

from fastapi import HTTPException, Request, WebSocket

SESSION_COOKIE_NAME = "vortex_session"
_EPHEMERAL_FALLBACK_SECRET = secrets.token_bytes(32)


def get_api_key() -> str:
    return os.getenv("VORTEX_API_KEY", "").strip()


def get_device_key() -> str:
    return os.getenv("VORTEX_DEVICE_KEY", "").strip() or get_api_key()


def is_auth_enabled() -> bool:
    return bool(get_api_key())


def is_production() -> bool:
    env_val = os.getenv("VORTEX_ENV", os.getenv("ENV", "")).strip().lower()
    return env_val in ("prod", "production") or bool(os.getenv("RENDER"))


def _get_signing_secret() -> bytes:
    explicit = os.getenv("VORTEX_SESSION_SECRET", "").strip()
    if explicit:
        return hashlib.sha256(explicit.encode("utf-8")).digest()
    api_key = get_api_key()
    if api_key:
        return hashlib.sha256(f"{api_key}:vortex-edge-session".encode("utf-8")).digest()
    return _EPHEMERAL_FALLBACK_SECRET


def create_session_token(role: str = "operator", ttl_seconds: int = 86400) -> str:
    payload = {
        "role": role,
        "iat": int(time.time()),
        "exp": int(time.time()) + ttl_seconds,
        "nonce": secrets.token_hex(8),
    }
    raw_payload = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(raw_payload).decode("ascii").rstrip("=")
    sig = hmac.new(_get_signing_secret(), payload_b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    return f"{payload_b64}.{sig_b64}"


def verify_session_token(token: Optional[str]) -> Optional[Dict[str, object]]:
    if not token or "." not in token:
        return None
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            _get_signing_secret(), payload_b64.encode("ascii"), hashlib.sha256
        ).digest()
        expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
        if not hmac.compare_digest(sig_b64, expected_b64):
            return None

        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def _extract_header_token(headers: Dict[str, str], header_name: str = "x-api-key") -> str:
    lower_headers = {k.lower(): v for k, v in headers.items()}
    direct = lower_headers.get(header_name.lower(), "").strip()
    if direct:
        return direct
    auth_header = lower_headers.get("authorization", "").strip()
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    return ""


def verify_operator_credentials(request: Request) -> bool:
    api_key = get_api_key()
    if not api_key:
        return False

    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    session = verify_session_token(cookie_token)
    if session and session.get("role") == "operator":
        return True

    provided = _extract_header_token(dict(request.headers), "x-api-key")
    return bool(provided and secrets.compare_digest(provided, api_key))


def require_operator_auth(request: Request) -> None:
    if not is_auth_enabled():
        return
    if not verify_operator_credentials(request):
        raise HTTPException(status_code=401, detail="Operator authentication required")


def require_device_auth(request: Request) -> None:
    device_key = get_device_key()
    if not device_key:
        return

    # Allow authenticated dashboard/mobile operator sessions to test ingestion too
    if is_auth_enabled() and verify_operator_credentials(request):
        return

    provided = _extract_header_token(dict(request.headers), "x-device-key")
    if not provided:
        provided = _extract_header_token(dict(request.headers), "x-api-key")

    api_key = get_api_key()
    valid_device = bool(provided and secrets.compare_digest(provided, device_key))
    valid_operator = bool(api_key and provided and secrets.compare_digest(provided, api_key))
    if not (valid_device or valid_operator):
        raise HTTPException(status_code=401, detail="Device authentication required")


def require_strict_admin(request: Request) -> None:
    """
    Strictly protects dangerous configuration routes (.env writes) even in dev mode:
    requires VORTEX_API_KEY to be explicitly configured AND verified.
    """
    if not is_auth_enabled():
        raise HTTPException(
            status_code=403,
            detail="Runtime config modification is disabled until VORTEX_API_KEY is configured.",
        )
    if not verify_operator_credentials(request):
        raise HTTPException(status_code=401, detail="Admin authentication required")


async def verify_websocket_auth(websocket: WebSocket) -> bool:
    api_key = get_api_key()
    if not api_key:
        return True

    cookie_token = websocket.cookies.get(SESSION_COOKIE_NAME)
    session = verify_session_token(cookie_token)
    if session and session.get("role") == "operator":
        return True

    header_token = _extract_header_token(dict(websocket.headers), "x-api-key")
    if header_token and secrets.compare_digest(header_token, api_key):
        return True

    query_token = websocket.query_params.get("token", "").strip()
    if query_token and secrets.compare_digest(query_token, api_key):
        return True

    return False


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class RateLimiter:
    """Thread-safe sliding-window per-IP rate limiter dependency."""

    def __init__(self, max_requests: int, window_seconds: int, scope: str):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.scope = scope
        self._lock = threading.Lock()
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def __call__(self, request: Request) -> None:
        if os.getenv("VORTEX_DISABLE_RATE_LIMIT", "").lower() in ("1", "true", "yes"):
            return
        now = time.monotonic()
        cutoff = now - self.window_seconds
        key = f"{self.scope}:{get_client_ip(request)}"

        with self._lock:
            dq = self._hits[key]
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= self.max_requests:
                raise HTTPException(
                    status_code=429,
                    detail=f"Rate limit exceeded for {self.scope}. Please try again shortly.",
                )
            dq.append(now)


def sanitize_env_value(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if any(ch in cleaned for ch in ("\r", "\n", "\0")):
        raise HTTPException(status_code=400, detail=f"Invalid control characters in {field_name}")
    return cleaned


def validate_supabase_url(url: str) -> str:
    cleaned = sanitize_env_value(url, "supabase_url").rstrip("/")
    if not cleaned:
        return ""
    parsed = urlparse(cleaned)
    is_local_http = parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1")
    if parsed.scheme != "https" and not is_local_http:
        raise HTTPException(status_code=400, detail="SUPABASE_URL must use https://")
    if not parsed.netloc:
        raise HTTPException(status_code=400, detail="SUPABASE_URL must include a valid host")
    return cleaned
