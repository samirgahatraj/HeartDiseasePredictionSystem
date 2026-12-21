"""Clinic Administrator endpoints, user/assignment management, and admin seeding."""

import logging
import os
from flask import Blueprint, jsonify
from werkzeug.security import generate_password_hash
from database import get_db_cursor
from security import require_role
from validation import (
    ValidationError,
    parse_json_body,
    validate_email,
    validate_password,
    validate_positive_int,
    validate_required_str,
)

logger = logging.getLogger(__name__)

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def _is_valid_werkzeug_hash(pw_hash: str) -> bool:
    """Return True if stored hash looks like a genuine Werkzeug scrypt/pbkdf2 hash."""
    if not pw_hash or "..." in pw_hash or len(pw_hash) < 60:
        return False
    return pw_hash.startswith("scrypt:") or pw_hash.startswith("pbkdf2:")


def seed_default_admin() -> None:
    """Provision or repair the initial Clinic Admin purely from environment variables."""
    admin_email = os.environ.get("SEED_ADMIN_EMAIL", "").strip().lower()
    admin_password = os.environ.get("SEED_ADMIN_PASSWORD", "").strip()
    if not admin_email or not admin_password:
        logger.info("SEED_ADMIN_EMAIL or SEED_ADMIN_PASSWORD not set; skipping automatic admin seed.")
        return

    if not validate_email(admin_email):
        raise RuntimeError("SEED_ADMIN_EMAIL must be a valid email address.")
    valid_pw, pw_err = validate_password(admin_password, min_length=8)
    if not valid_pw:
        raise RuntimeError(f"Invalid SEED_ADMIN_PASSWORD: {pw_err}")

    try:
        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                "SELECT id, email, password, role FROM users WHERE LOWER(email) = %s LIMIT 1",
                (admin_email,),
            )
            by_email = cursor.fetchone()

            if by_email:
                if by_email.get("role") != "admin" or not _is_valid_werkzeug_hash(by_email.get("password", "")):
                    hashed_pw = generate_password_hash(admin_password)
                    cursor.execute(
                        "UPDATE users SET password = %s, role = 'admin' WHERE id = %s",
                        (hashed_pw, by_email["id"]),
                    )
                    logger.info("Repaired seeded administrator credentials for %s", admin_email)
                return

            cursor.execute("SELECT id, email, password FROM users WHERE role = 'admin' LIMIT 1")
            any_admin = cursor.fetchone()
            if any_admin:
                if not _is_valid_werkzeug_hash(any_admin.get("password", "")):
                    hashed_pw = generate_password_hash(admin_password)
                    cursor.execute(
                        "UPDATE users SET password = %s WHERE id = %s",
                        (hashed_pw, any_admin["id"]),
                    )
                    logger.info("Repaired invalid admin hash for %s", any_admin["email"])
                return

            hashed_pw = generate_password_hash(admin_password)
            cursor.execute(
                """
                INSERT INTO users (name, email, password, role)
                VALUES (%s, %s, %s, 'admin')
                """,
                ("Clinic Administrator", admin_email, hashed_pw),
            )
            logger.info("Default Clinic Administrator seeded: %s", admin_email)
    except Exception as exc:
        logger.warning("Admin seed check failed: %s", exc)


@admin_bp.route("/users", methods=["GET"])
@require_role("admin")
def get_all_users():
    """Return all users, doctors, and doctor-patient assignments (admin-only, no hashes)."""
    try:
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT id, name, email, COALESCE(role, 'patient') AS role, created_at
                FROM users
                ORDER BY created_at DESC, id DESC
                """
            )
            users = cursor.fetchall()

            cursor.execute(
                """
                SELECT id, doctor_id, name, email, 'doctor' AS role, specialization,
                       clinic_hospital, phone, created_at
                FROM doctors
                ORDER BY created_at DESC, id DESC
                """
            )
            doctors = cursor.fetchall()

            cursor.execute(
                """
                SELECT dpa.id, dpa.doctor_id, d.doctor_id AS doctor_code, d.name AS doctor_name,
                       dpa.patient_id, u.name AS patient_name, u.email AS patient_email,
                       dpa.assigned_at
                FROM doctor_patient_assignments dpa
                JOIN doctors d ON dpa.doctor_id = d.id
                JOIN users u ON dpa.patient_id = u.id
                ORDER BY dpa.assigned_at DESC, dpa.id DESC
                """
            )
            assignments = cursor.fetchall()

        return jsonify({
            "users": users,
            "doctors": doctors,
            "assignments": assignments,
            "total_users": len(users) + len(doctors),
        }), 200
    except Exception as exc:
        logger.error("get_all_users failed: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@admin_bp.route("/register", methods=["POST"])
@require_role("admin")
def register_admin():
    """Register a new clinic administrator (requires authenticated admin)."""
    try:
        data = parse_json_body()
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
                return jsonify({"error": "A user with this email address already exists"}), 409

        hashed_pw = generate_password_hash(password)
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO users (name, email, password, role)
                VALUES (%s, %s, %s, 'admin')
                """,
                (name, email, hashed_pw),
            )
            new_id = cursor.lastrowid

        return jsonify({
            "message": "Clinic Administrator registered successfully",
            "id": new_id,
            "name": name,
            "email": email,
            "role": "admin",
        }), 201

    except ValidationError as exc:
        return jsonify({"error": exc.message, "details": exc.details}), 400
    except Exception as exc:
        logger.error("register_admin failed: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@admin_bp.route("/stats", methods=["GET"])
@require_role("admin")
def admin_stats():
    """Return high-level administrative metrics."""
    try:
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute("SELECT COUNT(*) AS count FROM users WHERE role = 'patient' OR role IS NULL")
            patient_count = cursor.fetchone()["count"]

            cursor.execute("SELECT COUNT(*) AS count FROM doctors")
            doctor_count = cursor.fetchone()["count"]

            cursor.execute("SELECT COUNT(*) AS count FROM users WHERE role = 'admin'")
            admin_count = cursor.fetchone()["count"]

            cursor.execute("SELECT COUNT(*) AS count FROM predictions")
            prediction_count = cursor.fetchone()["count"]

            cursor.execute("SELECT COUNT(*) AS count FROM doctor_patient_assignments")
            assignment_count = cursor.fetchone()["count"]

        return jsonify({
            "patients": patient_count,
            "doctors": doctor_count,
            "admins": admin_count,
            "predictions": prediction_count,
            "assignments": assignment_count,
        }), 200
    except Exception as exc:
        logger.error("admin_stats failed: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@admin_bp.route("/assignments", methods=["GET"])
@require_role("admin")
def list_assignments():
    """List all doctor-patient assignments (admin-only)."""
    try:
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT dpa.id, dpa.doctor_id, d.doctor_id AS doctor_code, d.name AS doctor_name,
                       dpa.patient_id, u.name AS patient_name, u.email AS patient_email,
                       dpa.assigned_at
                FROM doctor_patient_assignments dpa
                JOIN doctors d ON dpa.doctor_id = d.id
                JOIN users u ON dpa.patient_id = u.id
                ORDER BY dpa.assigned_at DESC, dpa.id DESC
                """
            )
            rows = cursor.fetchall()
        return jsonify(rows), 200
    except Exception as exc:
        logger.error("list_assignments failed: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@admin_bp.route("/assignments", methods=["POST"])
@require_role("admin")
def create_assignment():
    """Assign a patient to a doctor (admin-only)."""
    try:
        from flask import request

        data = parse_json_body()
        doctor_id = validate_positive_int(data.get("doctor_id"), "doctor_id")
        patient_id = validate_positive_int(data.get("patient_id"), "patient_id")
        admin_id = request.user.get("user_id")

        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute("SELECT id FROM doctors WHERE id = %s", (doctor_id,))
            if not cursor.fetchone():
                return jsonify({"error": "Doctor not found"}), 404

            cursor.execute(
                "SELECT id, COALESCE(role, 'patient') AS role FROM users WHERE id = %s",
                (patient_id,),
            )
            patient = cursor.fetchone()
            if not patient or patient["role"] != "patient":
                return jsonify({"error": "Patient not found"}), 404

            cursor.execute(
                """
                SELECT id FROM doctor_patient_assignments
                WHERE doctor_id = %s AND patient_id = %s
                """,
                (doctor_id, patient_id),
            )
            existing = cursor.fetchone()
            if existing:
                return jsonify({"error": "Patient is already assigned to this doctor"}), 409

            cursor.execute(
                """
                INSERT INTO doctor_patient_assignments (doctor_id, patient_id, assigned_by)
                VALUES (%s, %s, %s)
                """,
                (doctor_id, patient_id, admin_id),
            )
            assignment_id = cursor.lastrowid

        return jsonify({
            "message": "Patient assigned to doctor successfully",
            "id": assignment_id,
            "doctor_id": doctor_id,
            "patient_id": patient_id,
        }), 201

    except ValidationError as exc:
        return jsonify({"error": exc.message, "details": exc.details}), 400
    except Exception as exc:
        logger.error("create_assignment failed: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@admin_bp.route("/assignments/<int:assignment_id>", methods=["DELETE"])
@require_role("admin")
def delete_assignment(assignment_id: int):
    """Remove a doctor-patient assignment (admin-only)."""
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("DELETE FROM doctor_patient_assignments WHERE id = %s", (assignment_id,))
            if cursor.rowcount == 0:
                return jsonify({"error": "Assignment not found"}), 404
        return jsonify({"message": "Assignment removed successfully"}), 200
    except Exception as exc:
        logger.error("delete_assignment failed: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500
