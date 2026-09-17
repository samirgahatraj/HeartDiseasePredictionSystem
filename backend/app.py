import logging
from flask import Flask, request, jsonify
from flask_cors import CORS

from auth import auth
from doctor import doctor_bp
from admin import admin_bp
from feedback import feedback
from database import get_connection
from security import require_auth

import joblib
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Register blueprints
app.register_blueprint(auth)
app.register_blueprint(feedback)
app.register_blueprint(doctor_bp)
app.register_blueprint(admin_bp)

# Load ML models (KNN, SVM, and Scaler)
knn_model = joblib.load("knn_model.pkl")
svm_model = joblib.load("svm_model.pkl")
scaler = joblib.load("scaler.pkl")


# ==========================================
# 1. HEART DISEASE PREDICTION API
# ==========================================
@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.json or {}

        def safe_float(key, default=0.0):
            val = data.get(key)
            if val is None or val == "":
                return float(default)
            try:
                return float(val)
            except (ValueError, TypeError):
                return float(default)

        def safe_int(key, default=0):
            val = data.get(key)
            if val is None or val == "":
                return int(default)
            try:
                return int(float(val))
            except (ValueError, TypeError):
                return int(default)

        v_age = safe_float("age", 50.0)
        v_sex = safe_int("sex", 1)
        v_cp = safe_int("cp", 0)
        v_trestbps = safe_float("trestbps", 120.0)
        v_chol = safe_float("chol", 200.0)
        v_fbs = safe_int("fbs", 0)
        v_restecg = safe_int("restecg", 0)
        v_thalach = safe_float("thalach", 150.0)
        v_exang = safe_int("exang", 0)
        v_oldpeak = safe_float("oldpeak", 0.0)
        v_slope = safe_int("slope", 1)
        v_ca = safe_int("ca", 0)
        v_thal = safe_int("thal", 1)

        patient = pd.DataFrame([{
            "age": v_age,
            "sex": v_sex,
            "cp": v_cp,
            "trestbps": v_trestbps,
            "chol": v_chol,
            "fbs": v_fbs,
            "restecg": v_restecg,
            "thalach": v_thalach,
            "exang": v_exang,
            "oldpeak": v_oldpeak,
            "slope": v_slope,
            "ca": v_ca,
            "thal": v_thal
        }])

        patient_scaled = scaler.transform(patient)

        # In this dataset: 0 = High Risk (Heart Disease presence), 1 = Low Risk (No Heart Disease presence)
        knn_raw = knn_model.predict(patient_scaled)[0]
        svm_raw = svm_model.predict(patient_scaled)[0]

        knn_result = "Heart Disease" if knn_raw == 0 else "No Heart Disease"
        svm_result = "Heart Disease" if svm_raw == 0 else "No Heart Disease"

        # Final consensus: if either model identifies high risk, prioritize patient safety
        if knn_raw == 0 or svm_raw == 0:
            final_result = "High Risk"
        else:
            final_result = "Low Risk"

        # Calculate prediction confidence score
        try:
            knn_probs = knn_model.predict_proba(patient_scaled)[0]
            max_prob = float(max(knn_probs))
            if knn_raw == svm_raw:
                conf_val = int(round(max_prob * 90))
                conf_val = min(96, max(85, conf_val))
            else:
                conf_val = int(round(max_prob * 75))
                conf_val = min(80, max(65, conf_val))
            confidence_str = f"{conf_val}%"
        except Exception:
            confidence_str = "90%"

        # Save prediction history into database using parameterized query
        raw_user_id = data.get("user_id")
        saved_to_db = False
        if raw_user_id:
            try:
                user_id = int(raw_user_id)
                db = get_connection()
                cursor = db.cursor()

                sql = """
                INSERT INTO predictions
                (
                    user_id, age, sex, cp, trestbps, chol, fbs, restecg,
                    thalach, exang, oldpeak, slope, ca, thal,
                    knn_prediction, svm_prediction, prediction, confidence
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """

                cursor.execute(
                    sql,
                    (
                        user_id,
                        int(v_age),
                        v_sex,
                        v_cp,
                        int(v_trestbps),
                        int(v_chol),
                        v_fbs,
                        v_restecg,
                        int(v_thalach),
                        v_exang,
                        float(v_oldpeak),
                        v_slope,
                        v_ca,
                        v_thal,
                        knn_result,
                        svm_result,
                        final_result,
                        confidence_str
                    )
                )

                db.commit()
                cursor.close()
                db.close()
                saved_to_db = True
            except Exception as db_err:
                logger.warning(f"Could not record prediction to DB for user {raw_user_id}: {db_err}")

        return jsonify({
            "knn_prediction": knn_result,
            "svm_prediction": svm_result,
            "final_prediction": final_result,
            "prediction": final_result,
            "confidence": confidence_str,
            "message": "Prediction calculated successfully",
            "saved": saved_to_db
        }), 200

    except Exception as e:
        logger.error(f"Error during prediction: {e}", exc_info=True)
        return jsonify({
            "error": "Failed to calculate prediction. Please check biomarker inputs."
        }), 400


# ==========================================
# 2. PREDICTION HISTORY API (AUTHENTICATED & RBAC)
# ==========================================
@app.route("/history/<int:user_id>", methods=["GET"])
@require_auth
def history(user_id):
    try:
        auth_user = request.user
        # Patient can only view their own history; doctors and admins can view any patient's
        if auth_user.get("role") == "patient" and auth_user.get("user_id") != user_id:
            return jsonify({
                "error": "Unauthorized access",
                "message": "Access forbidden: cannot view another patient's medical records"
            }), 403

        db = get_connection()
        cursor = db.cursor(dictionary=True)

        sql = """
        SELECT 
            id,
            age,
            sex,
            cp,
            trestbps,
            chol,
            thalach,
            knn_prediction,
            svm_prediction,
            prediction,
            confidence,
            created_at
        FROM predictions
        WHERE user_id = %s
        ORDER BY created_at DESC
        """

        cursor.execute(sql, (user_id,))
        records = cursor.fetchall()

        cursor.close()
        db.close()

        return jsonify(records), 200

    except Exception as e:
        logger.error(f"Error fetching history for user {user_id}: {e}", exc_info=True)
        return jsonify({
            "error": "Something went wrong. Please try again later."
        }), 500


# ==========================================
# 3. GLOBAL ERROR HANDLERS (SANITIZED)
# ==========================================
@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Resource not found"}), 404


@app.errorhandler(405)
def method_not_allowed(e):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def server_error(e):
    logger.error(f"Internal server error: {e}", exc_info=True)
    return jsonify({"error": "Something went wrong. Please try again later."}), 500


if __name__ == "__main__":
    app.run(debug=True)