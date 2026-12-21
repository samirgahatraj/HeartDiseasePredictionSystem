"""Patient feedback endpoints with strict role and ownership verification."""

import logging
from flask import Blueprint, request, jsonify
from database import get_db_cursor
from security import (
    is_patient_assigned_to_doctor,
    require_auth,
    require_role,
)
from validation import (
    ValidationError,
    parse_json_body,
    validate_positive_int,
    validate_rating,
    validate_required_str,
)

logger = logging.getLogger(__name__)

feedback = Blueprint("feedback", __name__)


@feedback.route("/feedback", methods=["POST"])
@feedback.route("/api/feedback", methods=["POST"])
@require_role("patient")
def submit_feedback():
    """Submit patient feedback strictly under the authenticated patient's identity."""
    try:
        data = parse_json_body()
        auth_user_id = int(request.user["user_id"])

        # S7 / impersonation prevention: reject mismatched user_id if sent
        if "user_id" in data and data.get("user_id") not in (None, ""):
            supplied_uid = validate_positive_int(data.get("user_id"), "user_id")
            if supplied_uid != auth_user_id:
                return jsonify({
                    "error": "Forbidden",
                    "message": "Cannot submit feedback on behalf of another user.",
                }), 403

        message = validate_required_str(
            data, "message", min_len=2, max_len=1000, label="Feedback message"
        )
        rating = validate_rating(data.get("rating"))

        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO feedback (user_id, message, rating)
                VALUES (%s, %s, %s)
                """,
                (auth_user_id, message, rating),
            )
            new_id = cursor.lastrowid

        return jsonify({
            "message": "Feedback submitted successfully",
            "id": new_id,
        }), 201

    except ValidationError as exc:
        return jsonify({"error": exc.message, "details": exc.details}), 400
    except Exception as exc:
        logger.error("Submit feedback error: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500


@feedback.route("/feedback/<int:user_id>", methods=["GET"])
@feedback.route("/api/feedback/<int:user_id>", methods=["GET"])
@require_auth
def get_user_feedback(user_id: int):
    """Fetch feedback history with strict patient/doctor/admin RBAC checks."""
    try:
        auth_user = request.user
        role = auth_user.get("role")
        auth_uid = auth_user.get("user_id")

        if role == "patient" and auth_uid != user_id:
            return jsonify({
                "error": "Forbidden",
                "message": "Access forbidden: cannot view other patients' feedback.",
            }), 403

        if role == "doctor" and not is_patient_assigned_to_doctor(auth_uid, user_id):
            return jsonify({
                "error": "Forbidden",
                "message": "Access forbidden: patient is not assigned to your care.",
            }), 403

        with get_db_cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT id, user_id, message, rating, created_at
                FROM feedback
                WHERE user_id = %s
                ORDER BY created_at DESC
                """,
                (user_id,),
            )
            records = cursor.fetchall()

        return jsonify(records), 200
    except Exception as exc:
        logger.error("Get feedback error: %s", exc, exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again later."}), 500
