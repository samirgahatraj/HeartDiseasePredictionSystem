import logging
from flask import Blueprint, request, jsonify
from database import get_connection
from werkzeug.security import generate_password_hash, check_password_hash
from security import (
    generate_auth_token,
    validate_email,
    validate_password,
    sanitize_str
)

logger = logging.getLogger(__name__)

auth = Blueprint("auth", __name__)


# ==========================================
# 1. USER REGISTRATION (PATIENT / ADMIN)
# ==========================================
@auth.route("/register", methods=["POST"])
def register():
    try:
        data = request.json or {}

        name = sanitize_str(data.get("name", ""), 100)
        email = sanitize_str(data.get("email", ""), 120).lower()
        password = str(data.get("password", "")).strip()
        role = sanitize_str(data.get("role", "patient"), 20).lower()

        # Enforce allowed roles
        if role not in ["patient", "admin"]:
            role = "patient"

        # Validate presence
        if not name or not email or not password:
            return jsonify({"error": "Name, email, and password are required"}), 400

        # Validate email format
        if not validate_email(email):
            return jsonify({"error": "Invalid email address format"}), 400

        # Validate password strength
        valid_pw, pw_err = validate_password(password, min_length=6)
        if not valid_pw:
            return jsonify({"error": pw_err}), 400

        db = get_connection()
        cursor = db.cursor(dictionary=True)

        # Parameterized query to check if email already exists
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            cursor.close()
            db.close()
            return jsonify({"error": "An account with this email address already exists"}), 409

        # Generate secure Werkzeug password hash
        hashed_password = generate_password_hash(password)

        # Parameterized prepared statement for insertion
        sql = """
        INSERT INTO users (name, email, password, role)
        VALUES (%s, %s, %s, %s)
        """
        cursor.execute(sql, (name, email, hashed_password, role))
        db.commit()

        new_user_id = cursor.lastrowid
        cursor.close()
        db.close()

        # Generate signed auth token for the newly registered user
        token = generate_auth_token(new_user_id, role, email, name)

        return jsonify({
            "message": "User registered successfully",
            "token": token,
            "user_id": new_user_id,
            "name": name,
            "email": email,
            "role": role
        }), 201

    except Exception as e:
        logger.error(f"Registration error: {e}", exc_info=True)
        return jsonify({
            "error": "Something went wrong. Please try again later."
        }), 500


# ==========================================
# 2. USER LOGIN (ROLE-BASED & PROTECTED)
# ==========================================
@auth.route("/login", methods=["POST"])
def login():
    try:
        data = request.json or {}
        identifier = sanitize_str(data.get("email") or data.get("doctor_id") or "", 120).lower()
        password = str(data.get("password", "")).strip()
        requested_role = sanitize_str(data.get("role", ""), 20).lower()

        if not identifier or not password:
            return jsonify({"error": "Please provide your email/ID and password"}), 400

        db = get_connection()
        cursor = db.cursor(dictionary=True)

        # 1. If explicit role requested is Doctor:
        if requested_role == "doctor":
            cursor.execute(
                """
                SELECT id, doctor_id, name, email, password, specialization, clinic_hospital, 'doctor' AS role
                FROM doctors 
                WHERE LOWER(email) = %s OR LOWER(doctor_id) = %s
                """,
                (identifier, identifier)
            )
            doctor = cursor.fetchone()
            cursor.close()
            db.close()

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
                    "clinic_hospital": doctor.get("clinic_hospital", "")
                }), 200
            else:
                return jsonify({"error": "Invalid credentials"}), 401

        # 2. Check users table for Patient or Admin
        cursor.execute(
            """
            SELECT id, name, email, password, COALESCE(role, 'patient') AS role
            FROM users 
            WHERE LOWER(email) = %s
            """,
            (identifier,)
        )
        user = cursor.fetchone()

        # If not found in users and no strict role requested, check if a doctor is signing in via general login
        if not user and (not requested_role or requested_role == "patient"):
            cursor.execute(
                """
                SELECT id, doctor_id, name, email, password, specialization, clinic_hospital, 'doctor' AS role
                FROM doctors 
                WHERE LOWER(email) = %s OR LOWER(doctor_id) = %s
                """,
                (identifier, identifier)
            )
            doctor = cursor.fetchone()
            if doctor and check_password_hash(doctor["password"], password):
                cursor.close()
                db.close()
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
                    "clinic_hospital": doctor.get("clinic_hospital", "")
                }), 200

        cursor.close()
        db.close()

        if user and check_password_hash(user["password"], password):
            actual_role = user.get("role") or "patient"

            # Enforce role matching when a specific role is requested
            if requested_role == "admin" and actual_role != "admin":
                return jsonify({
                    "error": "Unauthorized access",
                    "message": "Account does not have administrator privileges"
                }), 403

            if requested_role == "patient" and actual_role == "doctor":
                return jsonify({
                    "error": "Unauthorized access",
                    "message": "Please sign in through the Doctor portal"
                }), 403

            token = generate_auth_token(user["id"], actual_role, user["email"], user["name"])
            return jsonify({
                "message": "Login successful",
                "token": token,
                "user_id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "role": actual_role
            }), 200

        return jsonify({"error": "Invalid credentials"}), 401

    except Exception as e:
        logger.error(f"Login error: {e}", exc_info=True)
        return jsonify({
            "error": "Something went wrong. Please try again later."
        }), 500