from flask import Blueprint, request, jsonify
from database import get_connection
from werkzeug.security import generate_password_hash, check_password_hash
from security import require_role, validate_email, validate_password, sanitize_str

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def seed_default_admin():
    """Seeds a default verified Clinic Admin account if one does not already exist."""
    try:
        db = get_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1")
        existing_admin = cursor.fetchone()

        if not existing_admin:
            hashed_pw = generate_password_hash("adminPassword123")
            cursor.execute(
                """
                INSERT INTO users (name, email, password, role)
                VALUES (%s, %s, %s, %s)
                """,
                ("Clinic Administrator", "admin@cardio.org", hashed_pw, "admin")
            )
            db.commit()
            print("[SECURITY] Default Clinic Administrator account seeded: admin@cardio.org")

        cursor.close()
        db.close()
    except Exception as e:
        print(f"[SECURITY WARNING] Admin seed check: {e}")


# Run seed check at module import
seed_default_admin()


# ==========================================
# 1. ADMIN USER MANAGEMENT (Admin-only)
# ==========================================
@admin_bp.route("/users", methods=["GET"])
@require_role("admin")
def get_all_users():
    """
    Returns list of all users in the system.
    Only accessible by users with role = 'admin'.
    Excludes password hashes for security.
    """
    try:
        db = get_connection()
        cursor = db.cursor(dictionary=True)

        # Retrieve patients and admins from users table
        cursor.execute(
            """
            SELECT id, name, email, COALESCE(role, 'patient') AS role, created_at
            FROM users
            ORDER BY created_at DESC, id DESC
            """
        )
        users = cursor.fetchall()

        # Retrieve doctors
        cursor.execute(
            """
            SELECT id, doctor_id, name, email, 'doctor' AS role, specialization, clinic_hospital, phone, created_at
            FROM doctors
            ORDER BY created_at DESC, id DESC
            """
        )
        doctors = cursor.fetchall()

        cursor.close()
        db.close()

        return jsonify({
            "users": users,
            "doctors": doctors,
            "total_users": len(users) + len(doctors)
        }), 200

    except Exception as e:
        print(f"[ERROR] get_all_users failed: {e}")
        return jsonify({
            "error": "Something went wrong. Please try again later."
        }), 500


# ==========================================
# 2. ADMIN REGISTRATION / CREATE USER
# ==========================================
@admin_bp.route("/register", methods=["POST"])
def register_admin():
    """
    Register a new clinic administrator.
    Enforces strong password hashing and input sanitization.
    """
    try:
        data = request.json or {}
        name = sanitize_str(data.get("name", ""), 100)
        email = sanitize_str(data.get("email", ""), 120).lower()
        password = str(data.get("password", "")).strip()

        if not name or not email or not password:
            return jsonify({"error": "Name, email, and password are required"}), 400

        if not validate_email(email):
            return jsonify({"error": "Invalid email address format"}), 400

        valid_pw, pw_err = validate_password(password, min_length=6)
        if not valid_pw:
            return jsonify({"error": pw_err}), 400

        db = get_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            cursor.close()
            db.close()
            return jsonify({"error": "A user with this email address already exists"}), 409

        hashed_pw = generate_password_hash(password)
        cursor.execute(
            """
            INSERT INTO users (name, email, password, role)
            VALUES (%s, %s, %s, 'admin')
            """,
            (name, email, hashed_pw)
        )
        db.commit()
        new_id = cursor.lastrowid
        cursor.close()
        db.close()

        return jsonify({
            "message": "Clinic Administrator registered successfully",
            "id": new_id,
            "email": email,
            "role": "admin"
        }), 201

    except Exception as e:
        print(f"[ERROR] register_admin failed: {e}")
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


# ==========================================
# 3. ADMIN SYSTEM OVERVIEW STATS
# ==========================================
@admin_bp.route("/stats", methods=["GET"])
@require_role("admin")
def admin_stats():
    """Returns high-level administrative metrics."""
    try:
        db = get_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) AS count FROM users WHERE role = 'patient' OR role IS NULL")
        patient_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM doctors")
        doctor_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM users WHERE role = 'admin'")
        admin_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM predictions")
        prediction_count = cursor.fetchone()["count"]

        cursor.close()
        db.close()

        return jsonify({
            "patients": patient_count,
            "doctors": doctor_count,
            "admins": admin_count,
            "predictions": prediction_count
        }), 200

    except Exception as e:
        print(f"[ERROR] admin_stats failed: {e}")
        return jsonify({"error": "Something went wrong. Please try again later."}), 500
