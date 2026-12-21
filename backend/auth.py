"""Authentication routes (patient registration and role-aware login)."""

import logging
from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_cursor
from limiter import limiter
from security import generate_auth_token
from validation import (
    ValidationError,
    parse_json_body,
    sanitize_str,
    validate_email,
    validate_password,
    validate_required_str,
)

logger = logging.getLogger(__name__)

auth = Blueprint("auth", __name__)


@auth.route("/register", methods=["POST"])
@auth.route("/api/register", methods=["POST"])
def register():
    """Public registration endpoint: strictly restricted to patient accounts."""
    try:
        data = parse_json_body()

        # S1: Never allow clients to select elevated roles via public signup
        if "role" in data and data.get("role") is not None:
            requested_role = sanitize_str(data.get("role"), 20).lower()
            if requested_role and requested_role != "patient":
                return jsonify({
                    "error": "Forbidden",
                    "message": "Public registration is restricted to patient accounts.",
                }), 403

        name = validate_required_str(data, "name", min_len=2, max_len=100, label="Full name")
        email = validate_required_str(data, "email", min_len=3, max_len=120, label="Email").lower()
        if not validate_email(email):
            return jsonify({"error": "Invalid email address format"}), 400

        raw_pw = data.get("password")
        if not isinstance(raw_pw, str):
            return jsonify({"error": "Password is required"}), 400
        password = raw_pw.strip()
        valid_pw, pw_err = validate_password(password, min_length=8)
        if not valid_pw:
            return jsonify({"error": pw_err}), 400

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute("SELECT id FROM users WHERE LOWER(email) = %s", (email,))
            if cursor.fetchone():
                return jsonify({"error": "An account with this email address already exists"}), 409

        hashed_password = generate_password_hash(password)
        role = "patient"

        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO users (name, email, password, role)
                VALUES (%s, %s, %s, %s)
                """,
                (name, email, hashed_password, role),
            )
            new_user_id = cursor.lastrowid

        token = generate_auth_token(new_user_id, role, email, name)
        return jsonify({
            "message": "Patient registered successfully",
            "token": token,
            "user_id": new_user_id,
            "name": name,
            "email": email,
            "role": role,
        }), 201

    except ValidationError as exc:
        return jsonify({"error": exc.message, "details": exc.details}), 400
    except Exception as exc:
        logger.error("Registration error: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@auth.route("/login", methods=["POST"])
@auth.route("/api/login", methods=["POST"])
@limiter.limit("10 per minute")
def login():
    """Authenticate a patient, doctor, or admin and issue a signed JWT."""
    try:
        data = parse_json_body()
        identifier = sanitize_str(
            data.get("email") or data.get("doctor_id") or "", 120
        ).lower()
        raw_pw = data.get("password")
        password = raw_pw.strip() if isinstance(raw_pw, str) else ""
        requested_role = sanitize_str(data.get("role", ""), 20).lower()

        if requested_role and requested_role not in {"patient", "doctor", "admin"}:
            return jsonify({"error": "Invalid role specified"}), 400

        if not identifier or not password:
            return jsonify({"error": "Please provide your email/ID and password"}), 400

        # 1. Explicit doctor login
        if requested_role == "doctor":
            with get_db_cursor(dictionary=True) as cursor:
                cursor.execute(
                    """
                    SELECT id, doctor_id, name, email, password, specialization, clinic_hospital
                    FROM doctors
                    WHERE LOWER(email) = %s OR LOWER(doctor_id) = %s
                    """,
                    (identifier, identifier),
                )
                doctor = cursor.fetchone()

            if doctor and check_password_hash(doctor["password"], password):
                token = generate_auth_token(doctor["id"], "doctor", doctor["email"], doctor["name"])
                return jsonify({
                    "message": "Doctor login successful",
                    "token": token,
                    "user_id": doctor["id"],
                    "doctor_id": doctor["doctor_id"],
                    "name": doctor["name"],
                    "email": doctor["email"],
                    "role": "doctor",
                    "specialization": doctor["specialization"],
                    "clinic_hospital": doctor.get("clinic_hospital", ""),
                }), 200
            return jsonify({"error": "Invalid credentials"}), 401

        # 2. Check users table (patient or admin)
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT id, name, email, password, COALESCE(role, 'patient') AS role
                FROM users
                WHERE LOWER(email) = %s
                """,
                (identifier,),
            )
            user = cursor.fetchone()

            doctor = None
            if not user and not requested_role:
                cursor.execute(
                    """
                    SELECT id, doctor_id, name, email, password, specialization, clinic_hospital
                    FROM doctors
                    WHERE LOWER(email) = %s OR LOWER(doctor_id) = %s
                    """,
                    (identifier, identifier),
                )
                doctor = cursor.fetchone()

        if doctor and check_password_hash(doctor["password"], password):
            token = generate_auth_token(doctor["id"], "doctor", doctor["email"], doctor["name"])
            return jsonify({
                "message": "Doctor login successful",
                "token": token,
                "user_id": doctor["id"],
                "doctor_id": doctor["doctor_id"],
                "name": doctor["name"],
                "email": doctor["email"],
                "role": "doctor",
                "specialization": doctor["specialization"],
                "clinic_hospital": doctor.get("clinic_hospital", ""),
            }), 200

        if user and check_password_hash(user["password"], password):
            actual_role = (user.get("role") or "patient").lower()

            if requested_role == "admin" and actual_role != "admin":
                return jsonify({
                    "error": "Unauthorized access",
                    "message": "Account does not have administrator privileges",
                }), 403

            if requested_role == "patient" and actual_role != "patient":
                return jsonify({
                    "error": "Unauthorized access",
                    "message": "Please sign in through your role-specific portal",
                }), 403

            token = generate_auth_token(user["id"], actual_role, user["email"], user["name"])
            return jsonify({
                "message": "Login successful",
                "token": token,
                "user_id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "role": actual_role,
            }), 200

        return jsonify({"error": "Invalid credentials"}), 401

    except ValidationError as exc:
        return jsonify({"error": exc.message, "details": exc.details}), 400
    except Exception as exc:
        logger.error("Login error: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500
