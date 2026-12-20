"""Doctor and clinic endpoints with admin-only provisioning and scoped access."""

import logging
from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_cursor
from limiter import limiter
from security import (
    generate_auth_token,
    is_patient_assigned_to_doctor,
    require_role,
)
from validation import (
    ValidationError,
    parse_json_body,
    sanitize_str,
    validate_doctor_registration,
    validate_positive_int,
    validate_required_str,
)

logger = logging.getLogger(__name__)

doctor_bp = Blueprint("doctor", __name__, url_prefix="/api/doctor")


@doctor_bp.route("/register", methods=["POST"])
@require_role("admin")
def register_doctor():
    """Provision a new doctor account (Admin-only)."""
    try:
        data = parse_json_body()
        clean = validate_doctor_registration(data)

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id FROM doctors WHERE LOWER(email) = %s OR LOWER(doctor_id) = %s",
                (clean["email"], clean["doctor_id"].lower()),
            )
            if cursor.fetchone():
                return jsonify({"error": "Doctor with this Email or Doctor ID already exists"}), 409

        hashed_pw = generate_password_hash(clean["password"])

        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO doctors
                (doctor_id, name, email, password, specialization, clinic_hospital, phone)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    clean["doctor_id"],
                    clean["name"],
                    clean["email"],
                    hashed_pw,
                    clean["specialization"],
                    clean["clinic_hospital"],
                    clean["phone"],
                ),
            )
            new_id = cursor.lastrowid

        return jsonify({
            "message": "Doctor account provisioned successfully",
            "id": new_id,
            "doctor_id": clean["doctor_id"],
            "name": clean["name"],
            "email": clean["email"],
            "specialization": clean["specialization"],
            "clinic_hospital": clean["clinic_hospital"],
            "phone": clean["phone"],
            "role": "doctor",
        }), 201

    except ValidationError as exc:
        return jsonify({"error": exc.message, "details": exc.details}), 400
    except Exception as exc:
        logger.error("Doctor registration error: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@doctor_bp.route("/login", methods=["POST"])
@limiter.limit("10 per minute")
def login_doctor():
    """Authenticate an accredited doctor via email or doctor_id."""
    try:
        data = parse_json_body()
        identifier = sanitize_str(
            data.get("email") or data.get("doctor_id") or "", 120
        ).lower()
        raw_pw = data.get("password")
        password = raw_pw.strip() if isinstance(raw_pw, str) else ""

        if not identifier or not password:
            return jsonify({"error": "Please provide your Doctor ID/Email and password"}), 400

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT id, doctor_id, name, email, password, specialization, clinic_hospital, phone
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
                "id": doctor["id"],
                "doctor_id": doctor["doctor_id"],
                "name": doctor["name"],
                "email": doctor["email"],
                "specialization": doctor["specialization"],
                "clinic_hospital": doctor["clinic_hospital"],
                "role": "doctor",
            }), 200

        return jsonify({"error": "Invalid Doctor ID/Email or password"}), 401

    except ValidationError as exc:
        return jsonify({"error": exc.message, "details": exc.details}), 400
    except Exception as exc:
        logger.error("Doctor login error: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@doctor_bp.route("/dashboard-stats", methods=["GET"])
@require_role("doctor", "admin")
def dashboard_stats():
    """Return clinical KPIs scoped to assigned patients for doctors (or all for admin)."""
    try:
        auth_user = request.user
        is_doctor = auth_user.get("role") == "doctor"
        doc_id = auth_user.get("user_id")

        with get_db_cursor(dictionary=True) as cursor:
            if is_doctor:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM doctor_patient_assignments dpa
                    JOIN users u ON dpa.patient_id = u.id
                    WHERE dpa.doctor_id = %s AND (u.role = 'patient' OR u.role IS NULL)
                    """,
                    (doc_id,),
                )
                total_patients = cursor.fetchone()["total"]

                cursor.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM predictions p
                    JOIN doctor_patient_assignments dpa ON p.user_id = dpa.patient_id
                    WHERE dpa.doctor_id = %s
                    """,
                    (doc_id,),
                )
                total_predictions = cursor.fetchone()["total"]

                cursor.execute(
                    """
                    SELECT COUNT(DISTINCT p.user_id) AS total
                    FROM predictions p
                    JOIN doctor_patient_assignments dpa ON p.user_id = dpa.patient_id
                    WHERE dpa.doctor_id = %s AND LOWER(p.prediction) LIKE '%high%'
                    """,
                    (doc_id,),
                )
                high_risk_patients = cursor.fetchone()["total"]

                cursor.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM predictions p
                    JOIN doctor_patient_assignments dpa ON p.user_id = dpa.patient_id
                    WHERE dpa.doctor_id = %s AND LOWER(p.prediction) LIKE '%low%'
                    """,
                    (doc_id,),
                )
                low_risk_predictions = cursor.fetchone()["total"]

                cursor.execute(
                    """
                    SELECT
                        p.id, p.user_id,
                        COALESCE(u.name, CONCAT('Patient #', p.user_id)) AS patient_name,
                        u.email AS patient_email,
                        p.age, p.sex, p.trestbps, p.chol, p.thalach,
                        p.knn_prediction, p.svm_prediction, p.prediction,
                        p.knn_probability, p.svm_probability, p.consensus_probability,
                        p.confidence, p.created_at
                    FROM predictions p
                    JOIN doctor_patient_assignments dpa ON p.user_id = dpa.patient_id
                    LEFT JOIN users u ON p.user_id = u.id
                    WHERE dpa.doctor_id = %s
                    ORDER BY p.created_at DESC
                    LIMIT 5
                    """,
                    (doc_id,),
                )
                recent_records = cursor.fetchall()
            else:
                cursor.execute("SELECT COUNT(*) AS total FROM users WHERE role = 'patient' OR role IS NULL")
                total_patients = cursor.fetchone()["total"]

                cursor.execute("SELECT COUNT(*) AS total FROM predictions")
                total_predictions = cursor.fetchone()["total"]

                cursor.execute(
                    """
                    SELECT COUNT(DISTINCT user_id) AS total
                    FROM predictions
                    WHERE LOWER(prediction) LIKE '%high%'
                    """
                )
                high_risk_patients = cursor.fetchone()["total"]

                cursor.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM predictions
                    WHERE LOWER(prediction) LIKE '%low%'
                    """
                )
                low_risk_predictions = cursor.fetchone()["total"]

                cursor.execute(
                    """
                    SELECT
                        p.id, p.user_id,
                        COALESCE(u.name, CONCAT('Patient #', p.user_id)) AS patient_name,
                        u.email AS patient_email,
                        p.age, p.sex, p.trestbps, p.chol, p.thalach,
                        p.knn_prediction, p.svm_prediction, p.prediction,
                        p.knn_probability, p.svm_probability, p.consensus_probability,
                        p.confidence, p.created_at
                    FROM predictions p
                    LEFT JOIN users u ON p.user_id = u.id
                    ORDER BY p.created_at DESC
                    LIMIT 5
                    """
                )
                recent_records = cursor.fetchall()

        return jsonify({
            "total_patients": total_patients,
            "total_predictions": total_predictions,
            "high_risk_patients": high_risk_patients,
            "low_risk_predictions": low_risk_predictions,
            "recent_records": recent_records,
        }), 200
    except Exception as exc:
        logger.error("Failed to fetch stats: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@doctor_bp.route("/patients", methods=["GET"])
@require_role("doctor", "admin")
def get_patients():
    """List patients assigned to the authenticated doctor (or all patients for admin)."""
    try:
        search = sanitize_str(request.args.get("search", ""), 100)
        auth_user = request.user
        is_doctor = auth_user.get("role") == "doctor"
        doc_id = auth_user.get("user_id")

        query = """
        SELECT
            u.id,
            u.name,
            u.email,
            u.created_at,
            COUNT(p.id) AS total_assessments,
            MAX(p.created_at) AS last_assessment_date,
            (
                SELECT p2.prediction
                FROM predictions p2
                WHERE p2.user_id = u.id
                ORDER BY p2.created_at DESC
                LIMIT 1
            ) AS latest_prediction
        FROM users u
        """
        params = []
        if is_doctor:
            query += """
            JOIN doctor_patient_assignments dpa ON dpa.patient_id = u.id AND dpa.doctor_id = %s
            """
            params.append(doc_id)

        query += """
        LEFT JOIN predictions p ON u.id = p.user_id
        WHERE (u.role = 'patient' OR u.role IS NULL)
        """

        if search:
            query += " AND (LOWER(u.name) LIKE %s OR LOWER(u.email) LIKE %s)"
            params.extend([f"%{search.lower()}%", f"%{search.lower()}%"])

        query += " GROUP BY u.id, u.name, u.email, u.created_at ORDER BY last_assessment_date DESC, u.name ASC"

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(query, tuple(params))
            patients = cursor.fetchall()

        return jsonify(patients), 200
    except Exception as exc:
        logger.error("Failed to fetch patients: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@doctor_bp.route("/patients/<int:patient_id>", methods=["GET"])
@require_role("doctor", "admin")
def get_patient_details(patient_id: int):
    """Return patient profile, prediction timeline, and notes (requires assignment for doctors)."""
    try:
        auth_user = request.user
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, name, email, COALESCE(role, 'patient') AS role, created_at FROM users WHERE id = %s",
                (patient_id,),
            )
            patient = cursor.fetchone()
            if not patient or patient["role"] != "patient":
                return jsonify({"error": "Patient not found"}), 404

        if auth_user.get("role") == "doctor":
            if not is_patient_assigned_to_doctor(auth_user.get("user_id"), patient_id):
                return jsonify({
                    "error": "Forbidden",
                    "message": "Access forbidden: patient is not assigned to your care",
                }), 403

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT
                    id, age, sex, cp, trestbps, chol, fbs, restecg,
                    thalach, exang, oldpeak, slope, ca, thal,
                    knn_prediction, svm_prediction, prediction,
                    knn_probability, svm_probability, consensus_probability,
                    confidence, created_at
                FROM predictions
                WHERE user_id = %s
                ORDER BY created_at DESC
                """,
                (patient_id,),
            )
            predictions = cursor.fetchall()

            cursor.execute(
                """
                SELECT
                    n.id, n.doctor_id,
                    COALESCE(d.name, 'Attending Physician') AS doctor_name,
                    d.specialization, d.clinic_hospital,
                    n.notes, n.date
                FROM doctor_notes n
                LEFT JOIN doctors d ON n.doctor_id = d.id
                WHERE n.patient_id = %s
                ORDER BY n.date DESC
                """,
                (patient_id,),
            )
            notes = cursor.fetchall()

        return jsonify({
            "patient": patient,
            "predictions": predictions,
            "notes": notes,
        }), 200
    except Exception as exc:
        logger.error("Failed to fetch patient details: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@doctor_bp.route("/predictions", methods=["GET"])
@require_role("doctor", "admin")
def get_predictions_monitoring():
    """Return prediction logs scoped to assigned patients for doctors."""
    try:
        risk_filter = sanitize_str(request.args.get("risk", ""), 10).lower()
        if risk_filter not in {"", "high", "low"}:
            return jsonify({"error": "Invalid risk filter. Allowed values: high, low"}), 400
        search = sanitize_str(request.args.get("search", ""), 100)

        auth_user = request.user
        is_doctor = auth_user.get("role") == "doctor"
        doc_id = auth_user.get("user_id")

        query = """
        SELECT
            p.id, p.user_id,
            COALESCE(u.name, CONCAT('Patient #', p.user_id)) AS patient_name,
            u.email AS patient_email,
            p.age, p.sex, p.cp, p.trestbps, p.chol, p.thalach,
            p.knn_prediction, p.svm_prediction, p.prediction,
            p.knn_probability, p.svm_probability, p.consensus_probability,
            p.confidence, p.created_at
        FROM predictions p
        LEFT JOIN users u ON p.user_id = u.id
        """
        params = []
        if is_doctor:
            query += " JOIN doctor_patient_assignments dpa ON p.user_id = dpa.patient_id AND dpa.doctor_id = %s "
            params.append(doc_id)

        query += " WHERE 1=1 "

        if risk_filter in {"high", "low"}:
            query += " AND LOWER(p.prediction) LIKE %s"
            params.append(f"%{risk_filter}%")

        if search:
            query += " AND (LOWER(u.name) LIKE %s OR LOWER(u.email) LIKE %s)"
            params.extend([f"%{search.lower()}%", f"%{search.lower()}%"])

        query += " ORDER BY p.created_at DESC"

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(query, tuple(params))
            records = cursor.fetchall()

        return jsonify(records), 200
    except Exception as exc:
        logger.error("Failed to fetch predictions: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@doctor_bp.route("/notes", methods=["POST"])
@require_role("doctor")
def add_doctor_note():
    """Save a clinical note strictly under the authenticated doctor's identity."""
    try:
        data = parse_json_body()
        auth_doctor_id = int(request.user["user_id"])

        # S4: Reject attempts to impersonate another doctor via request body
        if "doctor_id" in data and data.get("doctor_id") not in (None, ""):
            supplied_doctor_id = validate_positive_int(data.get("doctor_id"), "doctor_id")
            if supplied_doctor_id != auth_doctor_id:
                return jsonify({
                    "error": "Forbidden",
                    "message": "Cannot author clinical notes under another doctor's identity.",
                }), 403

        pat_id_int = validate_positive_int(data.get("patient_id"), "patient_id")
        notes = validate_required_str(data, "notes", min_len=2, max_len=2000, label="Clinical notes")

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, COALESCE(role, 'patient') AS role FROM users WHERE id = %s",
                (pat_id_int,),
            )
            patient = cursor.fetchone()
            if not patient or patient["role"] != "patient":
                return jsonify({"error": "Patient not found"}), 404

        if not is_patient_assigned_to_doctor(auth_doctor_id, pat_id_int):
            return jsonify({
                "error": "Forbidden",
                "message": "Access forbidden: patient is not assigned to your care.",
            }), 403

        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO doctor_notes (doctor_id, patient_id, notes)
                VALUES (%s, %s, %s)
                """,
                (auth_doctor_id, pat_id_int, notes),
            )
            new_id = cursor.lastrowid

        return jsonify({
            "message": "Clinical note saved successfully",
            "id": new_id,
            "doctor_id": auth_doctor_id,
            "patient_id": pat_id_int,
        }), 201

    except ValidationError as exc:
        return jsonify({"error": exc.message, "details": exc.details}), 400
    except Exception as exc:
        logger.error("Failed to save note: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@doctor_bp.route("/notes/<int:patient_id>", methods=["GET"])
@require_role("doctor", "admin")
def get_patient_notes(patient_id: int):
    """Fetch clinical notes for a patient (requires assignment for doctors)."""
    try:
        auth_user = request.user
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, COALESCE(role, 'patient') AS role FROM users WHERE id = %s",
                (patient_id,),
            )
            patient = cursor.fetchone()
            if not patient or patient["role"] != "patient":
                return jsonify({"error": "Patient not found"}), 404

        if auth_user.get("role") == "doctor":
            if not is_patient_assigned_to_doctor(auth_user.get("user_id"), patient_id):
                return jsonify({
                    "error": "Forbidden",
                    "message": "Access forbidden: patient is not assigned to your care.",
                }), 403

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT
                    n.id, n.doctor_id,
                    COALESCE(d.name, 'Attending Physician') AS doctor_name,
                    d.specialization, d.clinic_hospital,
                    n.notes, n.date
                FROM doctor_notes n
                LEFT JOIN doctors d ON n.doctor_id = d.id
                WHERE n.patient_id = %s
                ORDER BY n.date DESC
                """,
                (patient_id,),
            )
            notes = cursor.fetchall()

        return jsonify(notes), 200
    except Exception as exc:
        logger.error("Failed to fetch notes: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@doctor_bp.route("/reports/<int:prediction_id>", methods=["GET"])
@require_role("doctor", "admin")
def get_prediction_report(prediction_id: int):
    """Fetch diagnostic report data for a prediction (requires assignment for doctors)."""
    try:
        auth_user = request.user
        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT
                    p.id, p.user_id, p.age, p.sex, p.cp, p.trestbps, p.chol, p.fbs, p.restecg,
                    p.thalach, p.exang, p.oldpeak, p.slope, p.ca, p.thal,
                    p.knn_prediction, p.svm_prediction, p.prediction,
                    p.knn_probability, p.svm_probability, p.consensus_probability,
                    p.confidence, p.created_at,
                    COALESCE(u.name, CONCAT('Patient #', p.user_id)) AS patient_name,
                    u.email AS patient_email,
                    u.created_at AS member_since
                FROM predictions p
                LEFT JOIN users u ON p.user_id = u.id
                WHERE p.id = %s
                """,
                (prediction_id,),
            )
            prediction = cursor.fetchone()

        if not prediction:
            return jsonify({"error": "Prediction record not found"}), 404

        if auth_user.get("role") == "doctor":
            if not is_patient_assigned_to_doctor(auth_user.get("user_id"), prediction["user_id"]):
                return jsonify({
                    "error": "Forbidden",
                    "message": "Access forbidden: patient is not assigned to your care.",
                }), 403

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT
                    n.notes, n.date,
                    d.name AS doctor_name, d.specialization, d.clinic_hospital
                FROM doctor_notes n
                LEFT JOIN doctors d ON n.doctor_id = d.id
                WHERE n.patient_id = %s
                ORDER BY n.date DESC
                LIMIT 1
                """,
                (prediction["user_id"],),
            )
            latest_note = cursor.fetchone()

        return jsonify({
            "prediction": prediction,
            "latest_note": latest_note,
        }), 200
    except Exception as exc:
        logger.error("Failed to generate report data: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500
