import logging
from flask import Blueprint, request, jsonify
from database import get_connection
from werkzeug.security import generate_password_hash, check_password_hash
from security import (
    generate_auth_token,
    require_role,
    validate_email,
    validate_password,
    sanitize_str
)

logger = logging.getLogger(__name__)

doctor_bp = Blueprint("doctor", __name__, url_prefix="/api/doctor")


# ==========================================
# 1. DOCTOR REGISTRATION
# ==========================================
@doctor_bp.route("/register", methods=["POST"])
def register_doctor():
    try:
        data = request.json or {}

        doctor_id = sanitize_str(data.get("doctor_id", ""), 50)
        name = sanitize_str(data.get("name", ""), 100)
        email = sanitize_str(data.get("email", ""), 120).lower()
        password = str(data.get("password", "")).strip()
        specialization = sanitize_str(data.get("specialization", ""), 100)
        clinic_hospital = sanitize_str(data.get("clinic_hospital", ""), 150)
        phone = sanitize_str(data.get("phone", ""), 20)

        # Validation
        if not all([doctor_id, name, email, password, specialization, clinic_hospital, phone]):
            return jsonify({"error": "All fields are required"}), 400

        if not validate_email(email):
            return jsonify({"error": "Invalid email address format"}), 400

        valid_pw, pw_err = validate_password(password, min_length=6)
        if not valid_pw:
            return jsonify({"error": pw_err}), 400

        db = get_connection()
        cursor = db.cursor(dictionary=True)

        # Check existing doctor via parameterized query
        cursor.execute(
            "SELECT id FROM doctors WHERE email = %s OR doctor_id = %s",
            (email, doctor_id)
        )
        existing = cursor.fetchone()
        if existing:
            cursor.close()
            db.close()
            return jsonify({"error": "Doctor with this Email or Doctor ID already exists"}), 409

        hashed_pw = generate_password_hash(password)

        sql = """
        INSERT INTO doctors 
        (doctor_id, name, email, password, specialization, clinic_hospital, phone)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(
            sql,
            (doctor_id, name, email, hashed_pw, specialization, clinic_hospital, phone)
        )
        db.commit()

        new_id = cursor.lastrowid
        cursor.close()
        db.close()

        token = generate_auth_token(new_id, "doctor", email, name)

        return jsonify({
            "message": "Doctor registered successfully",
            "token": token,
            "id": new_id,
            "doctor_id": doctor_id,
            "name": name,
            "role": "doctor"
        }), 201

    except Exception as e:
        logger.error(f"Doctor registration error: {e}", exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


# ==========================================
# 2. DOCTOR LOGIN
# ==========================================
@doctor_bp.route("/login", methods=["POST"])
def login_doctor():
    try:
        data = request.json or {}
        identifier = sanitize_str(data.get("email") or data.get("doctor_id") or "", 120).lower()
        password = str(data.get("password", "")).strip()

        if not identifier or not password:
            return jsonify({"error": "Please provide your Doctor ID/Email and password"}), 400

        db = get_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, doctor_id, name, email, password, specialization, clinic_hospital, phone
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
                "id": doctor["id"],
                "doctor_id": doctor["doctor_id"],
                "name": doctor["name"],
                "email": doctor["email"],
                "specialization": doctor["specialization"],
                "clinic_hospital": doctor["clinic_hospital"],
                "role": "doctor"
            }), 200
        else:
            return jsonify({"error": "Invalid Doctor ID/Email or password"}), 401

    except Exception as e:
        logger.error(f"Doctor login error: {e}", exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


# ==========================================
# 3. DOCTOR DASHBOARD STATS (PROTECTED)
# ==========================================
@doctor_bp.route("/dashboard-stats", methods=["GET"])
@require_role("doctor", "admin")
def dashboard_stats():
    try:
        db = get_connection()
        cursor = db.cursor(dictionary=True)

        # 1. Total Patients
        cursor.execute("SELECT COUNT(*) AS total FROM users WHERE role = 'patient' OR role IS NULL")
        total_patients = cursor.fetchone()["total"]

        # 2. Total Predictions
        cursor.execute("SELECT COUNT(*) AS total FROM predictions")
        total_predictions = cursor.fetchone()["total"]

        # 3. High Risk Patients Count
        cursor.execute("""
        SELECT COUNT(DISTINCT user_id) AS total 
        FROM predictions 
        WHERE LOWER(prediction) LIKE '%high%'
        """)
        high_risk_patients = cursor.fetchone()["total"]

        # 4. Low Risk Predictions Count
        cursor.execute("""
        SELECT COUNT(*) AS total 
        FROM predictions 
        WHERE LOWER(prediction) LIKE '%low%'
        """)
        low_risk_predictions = cursor.fetchone()["total"]

        # 5. Recent 5 prediction records with patient name (no password leak)
        cursor.execute("""
        SELECT 
            p.id,
            p.user_id,
            COALESCE(u.name, CONCAT('Patient #', p.user_id)) AS patient_name,
            u.email AS patient_email,
            p.age,
            p.sex,
            p.trestbps,
            p.chol,
            p.thalach,
            p.knn_prediction,
            p.svm_prediction,
            p.prediction,
            p.created_at
        FROM predictions p
        LEFT JOIN users u ON p.user_id = u.id
        ORDER BY p.created_at DESC
        LIMIT 5
        """)
        recent_records = cursor.fetchall()

        cursor.close()
        db.close()

        return jsonify({
            "total_patients": total_patients,
            "total_predictions": total_predictions,
            "high_risk_patients": high_risk_patients,
            "low_risk_predictions": low_risk_predictions,
            "recent_records": recent_records
        }), 200

    except Exception as e:
        logger.error(f"Failed to fetch stats: {e}", exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


# ==========================================
# 4. PATIENT MANAGEMENT: LIST ALL PATIENTS (PROTECTED)
# ==========================================
@doctor_bp.route("/patients", methods=["GET"])
@require_role("doctor", "admin")
def get_patients():
    try:
        search = sanitize_str(request.args.get("search", ""), 100)

        db = get_connection()
        cursor = db.cursor(dictionary=True)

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
        LEFT JOIN predictions p ON u.id = p.user_id
        WHERE (u.role = 'patient' OR u.role IS NULL)
        """
        params = []

        if search:
            query += " AND (LOWER(u.name) LIKE %s OR LOWER(u.email) LIKE %s)"
            params.extend([f"%{search.lower()}%", f"%{search.lower()}%"])

        query += " GROUP BY u.id, u.name, u.email, u.created_at ORDER BY last_assessment_date DESC, u.name ASC"

        cursor.execute(query, tuple(params))
        patients = cursor.fetchall()

        cursor.close()
        db.close()

        return jsonify(patients), 200

    except Exception as e:
        logger.error(f"Failed to fetch patients: {e}", exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


# ==========================================
# 5. PATIENT DETAILS & CLINICAL TIMELINE (PROTECTED)
# ==========================================
@doctor_bp.route("/patients/<int:patient_id>", methods=["GET"])
@require_role("doctor", "admin")
def get_patient_details(patient_id):
    try:
        db = get_connection()
        cursor = db.cursor(dictionary=True)

        # 1. Patient Profile (passwords excluded)
        cursor.execute("SELECT id, name, email, role, created_at FROM users WHERE id = %s", (patient_id,))
        patient = cursor.fetchone()
        if not patient:
            cursor.close()
            db.close()
            return jsonify({"error": "Patient not found"}), 404

        # 2. Prediction History
        cursor.execute("""
        SELECT 
            id,
            age,
            sex,
            cp,
            trestbps,
            chol,
            fbs,
            restecg,
            thalach,
            exang,
            oldpeak,
            slope,
            ca,
            thal,
            knn_prediction,
            svm_prediction,
            prediction,
            created_at
        FROM predictions
        WHERE user_id = %s
        ORDER BY created_at DESC
        """, (patient_id,))
        predictions = cursor.fetchall()

        # 3. Doctor Notes for this patient
        cursor.execute("""
        SELECT 
            n.id,
            n.doctor_id,
            COALESCE(d.name, 'Attending Physician') AS doctor_name,
            d.specialization,
            d.clinic_hospital,
            n.notes,
            n.date
        FROM doctor_notes n
        LEFT JOIN doctors d ON n.doctor_id = d.id
        WHERE n.patient_id = %s
        ORDER BY n.date DESC
        """, (patient_id,))
        notes = cursor.fetchall()

        cursor.close()
        db.close()

        return jsonify({
            "patient": patient,
            "predictions": predictions,
            "notes": notes
        }), 200

    except Exception as e:
        logger.error(f"Failed to fetch patient details: {e}", exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


# ==========================================
# 6. PREDICTION MONITORING (PROTECTED)
# ==========================================
@doctor_bp.route("/predictions", methods=["GET"])
@require_role("doctor", "admin")
def get_predictions_monitoring():
    try:
        risk_filter = sanitize_str(request.args.get("risk", ""), 10).lower()
        search = sanitize_str(request.args.get("search", ""), 100)

        db = get_connection()
        cursor = db.cursor(dictionary=True)

        query = """
        SELECT 
            p.id,
            p.user_id,
            COALESCE(u.name, CONCAT('Patient #', p.user_id)) AS patient_name,
            u.email AS patient_email,
            p.age,
            p.sex,
            p.cp,
            p.trestbps,
            p.chol,
            p.thalach,
            p.knn_prediction,
            p.svm_prediction,
            p.prediction,
            p.created_at
        FROM predictions p
        LEFT JOIN users u ON p.user_id = u.id
        WHERE 1=1
        """
        params = []

        if risk_filter in ["high", "low"]:
            query += " AND LOWER(p.prediction) LIKE %s"
            params.append(f"%{risk_filter}%")

        if search:
            query += " AND (LOWER(u.name) LIKE %s OR LOWER(u.email) LIKE %s)"
            params.extend([f"%{search.lower()}%", f"%{search.lower()}%"])

        query += " ORDER BY p.created_at DESC"

        cursor.execute(query, tuple(params))
        records = cursor.fetchall()

        cursor.close()
        db.close()

        return jsonify(records), 200

    except Exception as e:
        logger.error(f"Failed to fetch predictions: {e}", exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


# ==========================================
# 7. DOCTOR NOTES MODULE (PROTECTED)
# ==========================================
@doctor_bp.route("/notes", methods=["POST"])
@require_role("doctor", "admin")
def add_doctor_note():
    try:
        data = request.json or {}
        doctor_id = data.get("doctor_id")
        patient_id = data.get("patient_id")
        notes = sanitize_str(data.get("notes", ""), 2000)

        if not doctor_id or not patient_id or not notes:
            return jsonify({"error": "Doctor ID, Patient ID, and Notes text are required"}), 400

        try:
            doc_id_int = int(doctor_id)
            pat_id_int = int(patient_id)
        except (ValueError, TypeError):
            return jsonify({"error": "Invalid Doctor ID or Patient ID format"}), 400

        db = get_connection()
        cursor = db.cursor()

        sql = """
        INSERT INTO doctor_notes (doctor_id, patient_id, notes)
        VALUES (%s, %s, %s)
        """
        cursor.execute(sql, (doc_id_int, pat_id_int, notes))
        db.commit()

        new_id = cursor.lastrowid
        cursor.close()
        db.close()

        return jsonify({
            "message": "Clinical note saved successfully",
            "id": new_id
        }), 201

    except Exception as e:
        logger.error(f"Failed to save note: {e}", exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@doctor_bp.route("/notes/<int:patient_id>", methods=["GET"])
@require_role("doctor", "admin")
def get_patient_notes(patient_id):
    try:
        db = get_connection()
        cursor = db.cursor(dictionary=True)

        sql = """
        SELECT 
            n.id,
            n.doctor_id,
            COALESCE(d.name, 'Attending Physician') AS doctor_name,
            d.specialization,
            d.clinic_hospital,
            n.notes,
            n.date
        FROM doctor_notes n
        LEFT JOIN doctors d ON n.doctor_id = d.id
        WHERE n.patient_id = %s
        ORDER BY n.date DESC
        """
        cursor.execute(sql, (patient_id,))
        notes = cursor.fetchall()

        cursor.close()
        db.close()

        return jsonify(notes), 200

    except Exception as e:
        logger.error(f"Failed to fetch notes: {e}", exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


# ==========================================
# 8. CLINICAL REPORT DATA (PROTECTED)
# ==========================================
@doctor_bp.route("/reports/<int:prediction_id>", methods=["GET"])
@require_role("doctor", "admin")
def get_prediction_report(prediction_id):
    try:
        db = get_connection()
        cursor = db.cursor(dictionary=True)

        # Fetch prediction record joined with patient details (no password leak)
        sql = """
        SELECT 
            p.id, p.user_id, p.age, p.sex, p.cp, p.trestbps, p.chol, p.fbs, p.restecg,
            p.thalach, p.exang, p.oldpeak, p.slope, p.ca, p.thal,
            p.knn_prediction, p.svm_prediction, p.prediction, p.confidence, p.created_at,
            COALESCE(u.name, CONCAT('Patient #', p.user_id)) AS patient_name,
            u.email AS patient_email,
            u.created_at AS member_since
        FROM predictions p
        LEFT JOIN users u ON p.user_id = u.id
        WHERE p.id = %s
        """
        cursor.execute(sql, (prediction_id,))
        prediction = cursor.fetchone()

        if not prediction:
            cursor.close()
            db.close()
            return jsonify({"error": "Prediction record not found"}), 404

        # Fetch latest doctor note for this patient if exists
        cursor.execute("""
        SELECT 
            n.notes,
            n.date,
            d.name AS doctor_name,
            d.specialization,
            d.clinic_hospital
        FROM doctor_notes n
        LEFT JOIN doctors d ON n.doctor_id = d.id
        WHERE n.patient_id = %s
        ORDER BY n.date DESC
        LIMIT 1
        """, (prediction["user_id"],))
        latest_note = cursor.fetchone()

        cursor.close()
        db.close()

        return jsonify({
            "prediction": prediction,
            "latest_note": latest_note
        }), 200

    except Exception as e:
        logger.error(f"Failed to generate report data: {e}", exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500
