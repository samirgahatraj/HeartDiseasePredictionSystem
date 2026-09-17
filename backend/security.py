import hmac
import hashlib
import base64
import json
import time
import os
import re
from functools import wraps
from flask import request, jsonify

# Secret key for HMAC signing (can be overridden via environment variable)
SECURITY_SECRET = os.environ.get(
    "AUTH_SECRET_KEY",
    "cardio-secure-hmac-sha256-key-heart-disease-prediction-system-2026"
).encode("utf-8")

TOKEN_EXPIRATION_SECONDS = 86400 * 3  # 3 days validity


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _b64url_decode(s: str) -> bytes:
    padding = 4 - (len(s) % 4)
    if padding != 4:
        s += "=" * padding
    return base64.urlsafe_b64decode(s.encode("utf-8"))


def generate_auth_token(user_id, role, email, name=""):
    """
    Generates a cryptographically signed HMAC-SHA256 bearer token.
    Contains user_id, role, email, name, and expiration time.
    """
    payload = {
        "user_id": int(user_id),
        "role": str(role).lower().strip(),
        "email": str(email).lower().strip(),
        "name": str(name).strip(),
        "exp": int(time.time()) + TOKEN_EXPIRATION_SECONDS
    }
    payload_json = json.dumps(payload, separators=(',', ':'), sort_keys=True)
    payload_b64 = _b64url_encode(payload_json.encode("utf-8"))

    signature = hmac.new(SECURITY_SECRET, payload_b64.encode("utf-8"), hashlib.sha256).digest()
    sig_b64 = _b64url_encode(signature)

    return f"{payload_b64}.{sig_b64}"


def verify_auth_token(token: str):
    """
    Verifies token signature and expiration.
    Returns payload dictionary if valid, otherwise None.
    """
    if not token or not isinstance(token, str):
        return None

    parts = token.strip().split(".")
    if len(parts) != 2:
        return None

    payload_b64, sig_b64 = parts
    try:
        expected_sig = hmac.new(SECURITY_SECRET, payload_b64.encode("utf-8"), hashlib.sha256).digest()
        provided_sig = _b64url_decode(sig_b64)

        if not hmac.compare_digest(expected_sig, provided_sig):
            return None

        payload_bytes = _b64url_decode(payload_b64)
        payload = json.loads(payload_bytes.decode("utf-8"))

        if payload.get("exp", 0) < time.time():
            return None  # Token expired

        return payload
    except Exception:
        return None


def get_token_from_request():
    """Extracts bearer token from Authorization header or X-Access-Token."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    alt_token = request.headers.get("X-Access-Token", "")
    if alt_token:
        return alt_token.strip()
    return None


def require_auth(f):
    """Decorator to enforce that incoming request has a valid signed token."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = get_token_from_request()
        if not token:
            return jsonify({
                "error": "Unauthorized access",
                "message": "Authentication token is missing"
            }), 401

        payload = verify_auth_token(token)
        if not payload:
            return jsonify({
                "error": "Unauthorized access",
                "message": "Authentication token is invalid or expired"
            }), 401

        request.user = payload
        return f(*args, **kwargs)
    return decorated


def require_role(*allowed_roles):
    """
    Decorator to enforce Role-Based Access Control (RBAC).
    Accepts roles: 'patient', 'doctor', 'admin'.
    Returns 401 if unauthenticated, 403 if role is not authorized.
    """
    roles_lower = [r.lower().strip() for r in allowed_roles]

    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            token = get_token_from_request()
            if not token:
                return jsonify({
                    "error": "Unauthorized access",
                    "message": "Authentication token is missing"
                }), 401

            payload = verify_auth_token(token)
            if not payload:
                return jsonify({
                    "error": "Unauthorized access",
                    "message": "Authentication token is invalid or expired"
                }), 401

            user_role = str(payload.get("role", "")).lower().strip()
            if user_role not in roles_lower:
                return jsonify({
                    "error": "Unauthorized access",
                    "message": f"Access forbidden: requires role in {roles_lower}"
                }), 403

            request.user = payload
            return f(*args, **kwargs)
        return decorated
    return decorator


# ==========================================
# INPUT VALIDATION UTILITIES
# ==========================================

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")


def validate_email(email: str) -> bool:
    """Validates email format and bounds."""
    if not email or not isinstance(email, str):
        return False
    clean = email.strip()
    if len(clean) > 120 or len(clean) < 3:
        return False
    return bool(EMAIL_REGEX.match(clean))


def validate_password(password: str, min_length: int = 6) -> tuple[bool, str]:
    """Validates password length and format."""
    if not password or not isinstance(password, str):
        return False, "Password is required"
    if len(password) < min_length:
        return False, f"Password must be at least {min_length} characters"
    if len(password) > 128:
        return False, "Password is too long (maximum 128 characters)"
    return True, ""


def sanitize_str(val: str, max_length: int = 255) -> str:
    """Sanitizes user input string: strips whitespace and truncates safely."""
    if val is None:
        return ""
    s = str(val).strip()
    return s[:max_length]
