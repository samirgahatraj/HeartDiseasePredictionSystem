"""Flask application factory and core prediction / history REST API."""

import json
import logging
import os

import joblib
import pandas as pd
from flask import Flask, jsonify, redirect, request
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

from admin import admin_bp, seed_default_admin
from auth import auth
from config import BASE_DIR, get_auth_secret, get_cors_origins, get_db_config, is_production
from database import ensure_schema_migrations, get_db_cursor
from doctor import doctor_bp
from feedback import feedback
from limiter import limiter
from security import is_patient_assigned_to_doctor, require_auth, require_role
from validation import (
    ValidationError,
    parse_json_body,
    validate_positive_int,
    validate_prediction_features,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

ARTIFACTS_DIR = BASE_DIR / "ml_model" / "artifacts"
KNN_PIPELINE_PATH = ARTIFACTS_DIR / "knn_pipeline.joblib"
SVM_PIPELINE_PATH = ARTIFACTS_DIR / "svm_pipeline.joblib"
METRICS_PATH = ARTIFACTS_DIR / "evaluation_metrics.json"

OR_RULE_EXPLANATION = (
    "Safety-first OR consensus: High Risk is flagged if either the calibrated KNN model "
    "or the calibrated SVM model predicts Heart Disease (P(Disease) >= 0.50); "
    "Low Risk requires both models to predict No Heart Disease."
)


def _load_ml_artifacts() -> tuple:
    """Load the single canonical calibrated KNN and SVM pipelines and metrics."""
    if not KNN_PIPELINE_PATH.exists() or not SVM_PIPELINE_PATH.exists():
        raise RuntimeError(
            f"ML pipeline artifacts not found in {ARTIFACTS_DIR}. "
            "Run `python ml_model/train.py` first."
        )
    knn_pipe = joblib.load(KNN_PIPELINE_PATH)
    svm_pipe = joblib.load(SVM_PIPELINE_PATH)

    metrics = {}
    if METRICS_PATH.exists():
        with open(METRICS_PATH, "r", encoding="utf-8") as fh:
            metrics = json.load(fh)
    return knn_pipe, svm_pipe, metrics


def create_app(run_db_init: bool = True) -> Flask:
    """Create and configure the Flask application instance."""
    # Fail fast on startup if required secrets or DB config are missing
    get_auth_secret()
    get_db_config()
    cors_origins = get_cors_origins()

    flask_app = Flask(__name__)
    flask_app.config["RATELIMIT_ENABLED"] = (
        os.environ.get("RATELIMIT_ENABLED", "true").strip().lower() != "false"
    )

    trust_proxy = os.environ.get(
        "TRUST_PROXY",
        "true" if is_production() else "false",
    ).strip().lower() == "true"
    if trust_proxy:
        flask_app.wsgi_app = ProxyFix(
            flask_app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1
        )

    force_https = os.environ.get("FORCE_HTTPS", "false").strip().lower() == "true"

    CORS(
        flask_app,
        resources={r"/*": {"origins": cors_origins}},
        supports_credentials=False,
    )
    limiter.init_app(flask_app)

    if run_db_init:
        ensure_schema_migrations()
        seed_default_admin()

    knn_pipeline, svm_pipeline, eval_metrics = _load_ml_artifacts()
    flask_app.extensions["knn_pipeline"] = knn_pipeline
    flask_app.extensions["svm_pipeline"] = svm_pipeline
    flask_app.extensions["eval_metrics"] = eval_metrics

    @flask_app.before_request
    def enforce_https_if_configured():
        if force_https and not request.is_secure and request.path != "/health":
            https_url = request.url.replace("http://", "https://", 1)
            return redirect(https_url, code=301)

    @flask_app.after_request
    def attach_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if force_https or request.is_secure:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    # Register blueprints
    flask_app.register_blueprint(auth)
    flask_app.register_blueprint(feedback)
    flask_app.register_blueprint(doctor_bp)
    flask_app.register_blueprint(admin_bp)

    @flask_app.route("/health", methods=["GET"])
    @flask_app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok"}), 200

    @flask_app.route("/api/model-metrics", methods=["GET"])
    @require_auth
    def model_metrics():
        """Return evaluated nested 10-fold CV metrics for transparency."""
        return jsonify(flask_app.extensions["eval_metrics"]), 200

    @flask_app.route("/predict", methods=["POST"])
    @flask_app.route("/api/predict", methods=["POST"])
    @require_role("patient", "doctor")
    def predict():
        """Validate 13 clinical features, run calibrated KNN+SVM pipelines, and save record."""
        try:
            data = parse_json_body()
            auth_user = request.user
            role = auth_user.get("role")
            auth_uid = int(auth_user["user_id"])

            if role == "patient":
                if "user_id" in data and data.get("user_id") not in (None, ""):
                    supplied_uid = validate_positive_int(data.get("user_id"), "user_id")
                    if supplied_uid != auth_uid:
                        return jsonify({
                            "error": "Forbidden",
                            "message": "Cannot record prediction history for another patient.",
                        }), 403
                patient_id = auth_uid
            else:
                if "user_id" in data and data.get("user_id") not in (None, "") and "patient_id" not in data:
                    candidate_pid = validate_positive_int(data.get("user_id"), "user_id")
                else:
                    candidate_pid = validate_positive_int(data.get("patient_id"), "patient_id")

                with get_db_cursor(dictionary=True) as cursor:
                    cursor.execute(
                        "SELECT id, COALESCE(role, 'patient') AS role FROM users WHERE id = %s",
                        (candidate_pid,),
                    )
                    pat_row = cursor.fetchone()
                    if not pat_row or pat_row["role"] != "patient":
                        return jsonify({"error": "Patient not found"}), 404

                if not is_patient_assigned_to_doctor(auth_uid, candidate_pid):
                    return jsonify({
                        "error": "Forbidden",
                        "message": "Access forbidden: patient is not assigned to your care.",
                    }), 403
                patient_id = candidate_pid

            features = validate_prediction_features(data)
            patient_df = pd.DataFrame([features])

            knn_pipe = flask_app.extensions["knn_pipeline"]
            svm_pipe = flask_app.extensions["svm_pipeline"]

            # Label coding in heart.csv: 0 = Heart Disease, 1 = No Heart Disease
            knn_raw = int(knn_pipe.predict(patient_df)[0])
            svm_raw = int(svm_pipe.predict(patient_df)[0])

            knn_disease_idx = list(knn_pipe.classes_).index(0)
            svm_disease_idx = list(svm_pipe.classes_).index(0)

            knn_disease_prob = round(float(knn_pipe.predict_proba(patient_df)[0][knn_disease_idx]), 4)
            svm_disease_prob = round(float(svm_pipe.predict_proba(patient_df)[0][svm_disease_idx]), 4)

            knn_result = "Heart Disease" if knn_raw == 0 else "No Heart Disease"
            svm_result = "Heart Disease" if svm_raw == 0 else "No Heart Disease"
            final_result = "High Risk" if (knn_raw == 0 or svm_raw == 0) else "Low Risk"

            with get_db_cursor(commit=True) as cursor:
                cursor.execute(
                    """
                    INSERT INTO predictions
                    (
                        user_id, age, sex, cp, trestbps, chol, fbs, restecg,
                        thalach, exang, oldpeak, slope, ca, thal,
                        knn_prediction, svm_prediction, prediction,
                        knn_probability, svm_probability, consensus_probability, confidence
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NULL,NULL)
                    """,
                    (
                        patient_id,
                        int(round(features["age"])),
                        features["sex"],
                        features["cp"],
                        int(round(features["trestbps"])),
                        int(round(features["chol"])),
                        features["fbs"],
                        features["restecg"],
                        int(round(features["thalach"])),
                        features["exang"],
                        float(features["oldpeak"]),
                        features["slope"],
                        features["ca"],
                        features["thal"],
                        knn_result,
                        svm_result,
                        final_result,
                        knn_disease_prob,
                        svm_disease_prob,
                    ),
                )
                pred_id = cursor.lastrowid

            return jsonify({
                "id": pred_id,
                "user_id": patient_id,
                "knn_prediction": knn_result,
                "svm_prediction": svm_result,
                "knn_probability": knn_disease_prob,
                "svm_probability": svm_disease_prob,
                "final_prediction": final_result,
                "prediction": final_result,
                "classification_rule": OR_RULE_EXPLANATION,
                "disclaimer": "Screening aid only, not a medical diagnosis.",
                "message": "Prediction calculated successfully",
                "saved": True,
            }), 200

        except ValidationError as exc:
            return jsonify({"error": exc.message, "details": exc.details}), 400
        except Exception as exc:
            logger.error("Error during prediction: %s", exc, exc_info=True)
            return jsonify({"error": "Something went wrong. Please try again later."}), 500

    @flask_app.route("/history/<int:user_id>", methods=["GET"])
    @flask_app.route("/api/history/<int:user_id>", methods=["GET"])
    @require_auth
    def history(user_id: int):
        """Return prediction history with calibrated individual probabilities (legacy confidence omitted)."""
        try:
            auth_user = request.user
            role = auth_user.get("role")
            auth_uid = auth_user.get("user_id")

            if role == "patient" and auth_uid != user_id:
                return jsonify({
                    "error": "Forbidden",
                    "message": "Access forbidden: cannot view another patient's medical records.",
                }), 403

            if role == "doctor" and not is_patient_assigned_to_doctor(auth_uid, user_id):
                return jsonify({
                    "error": "Forbidden",
                    "message": "Access forbidden: patient is not assigned to your care.",
                }), 403

            with get_db_cursor(dictionary=True) as cursor:
                cursor.execute(
                    """
                    SELECT
                        id, age, sex, cp, trestbps, chol, thalach,
                        knn_prediction, svm_prediction, prediction,
                        knn_probability, svm_probability, created_at
                    FROM predictions
                    WHERE user_id = %s
                    ORDER BY created_at DESC
                    """,
                    (user_id,),
                )
                records = cursor.fetchall()

            for rec in records:
                rec["is_legacy_record"] = (
                    rec.get("knn_probability") is None or rec.get("svm_probability") is None
                )

            return jsonify(records), 200

        except Exception as exc:
            logger.error("Error fetching history for user %s: %s", user_id, exc, exc_info=True)
            return jsonify({"error": "Something went wrong. Please try again later."}), 500

    @flask_app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": "Bad request"}), 400

    @flask_app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Resource not found"}), 404

    @flask_app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"error": "Method not allowed"}), 405

    @flask_app.errorhandler(429)
    def ratelimit_exceeded(e):
        return jsonify({
            "error": "Too many requests",
            "message": "Too many login attempts. Please wait a minute and try again.",
        }), 429

    @flask_app.errorhandler(500)
    def server_error(e):
        logger.error("Internal server error: %s", e, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500

    return flask_app


if __name__ == "__main__":
    app = create_app()
    debug_mode = os.environ.get("FLASK_DEBUG", "false").strip().lower() == "true"
    host = os.environ.get("FLASK_HOST", "127.0.0.1").strip()
    port = int(os.environ.get("FLASK_PORT", "5000").strip())
    app.run(host=host, port=port, debug=debug_mode)
