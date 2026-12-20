"""JWT authentication, Role-Based Access Control (RBAC), and ownership guards."""

import logging
import time
from functools import wraps
import jwt
from flask import request, jsonify
from config import get_auth_secret
from database import get_db_cursor
from validation import validate_email, validate_password, sanitize_str  # re-exported for callers

logger = logging.getLogger(__name__)

JWT_ALGORITHM = "HS256"
TOKEN_EXPIRATION_SECONDS = 86400 * 3  # 3 days validity
ALLOWED_ROLES = {"patient", "doctor", "admin"}


def generate_auth_token(user_id: int, role: str, email: str, name: str = "") -> str:
    """Generate a signed PyJWT HS256 bearer token with explicit role and subject."""
    clean_role = str(role).lower().strip()
    if clean_role not in ALLOWED_ROLES:
        raise ValueError(f"Unsupported role for token generation: {role}")

    now = int(time.time())
    uid = int(user_id)
    payload = {
        "sub": f"{clean_role}:{uid}",
        "user_id": uid,
        "role": clean_role,
        "email": str(email).lower().strip(),
        "name": str(name).strip(),
        "iat": now,
        "exp": now + TOKEN_EXPIRATION_SECONDS,
    }
    secret = get_auth_secret()
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


def verify_auth_token(token: str) -> dict | None:
    """Verify PyJWT signature, expiration, and required claims."""
    if not token or not isinstance(token, str):
        return None
    try:
        secret = get_auth_secret()
        payload = jwt.decode(
            token.strip(),
            secret,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["exp", "sub", "user_id", "role"]},
        )
        role = str(payload.get("role", "")).lower().strip()
        if role not in ALLOWED_ROLES:
            return None
        uid = payload.get("user_id")
        if not isinstance(uid, int) or isinstance(uid, bool) or uid <= 0:
            return None
        if payload.get("sub") != f"{role}:{uid}":
            return None
        return payload
    except jwt.InvalidTokenError:
        return None
    except Exception:
        return None


def get_token_from_request() -> str | None:
    """Extract bearer token from Authorization header or X-Access-Token."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    alt_token = request.headers.get("X-Access-Token", "")
    if alt_token:
        return alt_token.strip()
    return None


def require_auth(f):
    """Decorator enforcing a valid authenticated JWT token."""

    @wraps(f)
    def decorated(*args, **kwargs):
        token = get_token_from_request()
        if not token:
            return jsonify({
                "error": "Unauthorized access",
                "message": "Authentication token is missing",
            }), 401

        payload = verify_auth_token(token)
        if not payload:
            return jsonify({
                "error": "Unauthorized access",
                "message": "Authentication token is invalid or expired",
            }), 401

        request.user = payload
        return f(*args, **kwargs)

    return decorated


def require_role(*allowed_roles):
    """Decorator enforcing both authentication and Role-Based Access Control."""
    roles_lower = [r.lower().strip() for r in allowed_roles]

    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            token = get_token_from_request()
            if not token:
                return jsonify({
                    "error": "Unauthorized access",
                    "message": "Authentication token is missing",
                }), 401

            payload = verify_auth_token(token)
            if not payload:
                return jsonify({
                    "error": "Unauthorized access",
                    "message": "Authentication token is invalid or expired",
                }), 401

            user_role = str(payload.get("role", "")).lower().strip()
            if user_role not in roles_lower:
                return jsonify({
                    "error": "Forbidden",
                    "message": f"Access forbidden: requires role in {roles_lower}",
                }), 403

            request.user = payload
            return f(*args, **kwargs)

        return decorated

    return decorator


def is_patient_assigned_to_doctor(doctor_id: int, patient_id: int) -> bool:
    """Verify whether a patient is assigned to the specified doctor."""
    with get_db_cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT 1
            FROM doctor_patient_assignments
            WHERE doctor_id = %s AND patient_id = %s
            LIMIT 1
            """,
            (int(doctor_id), int(patient_id)),
        )
        return cursor.fetchone() is not None
