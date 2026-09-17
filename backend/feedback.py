import logging
from flask import Blueprint, request, jsonify
from database import get_connection
from security import require_auth, sanitize_str

logger = logging.getLogger(__name__)

feedback = Blueprint("feedback", __name__)


# ==========================================
# 1. SUBMIT FEEDBACK (AUTHENTICATED)
# ==========================================
@feedback.route("/feedback", methods=["POST"])
@require_auth
def submit_feedback():
    try:
        data = request.json or {}

        # Default to authenticated user's ID for security
        auth_user_id = request.user.get("user_id")
        user_id = data.get("user_id", auth_user_id)
        try:
            user_id = int(user_id)
        except (ValueError, TypeError):
            user_id = auth_user_id

        # Patients cannot submit feedback impersonating other user IDs
        if request.user.get("role") == "patient" and user_id != auth_user_id:
            return jsonify({
                "error": "Unauthorized access",
                "message": "Cannot submit feedback on behalf of another user"
            }), 403

        raw_message = data.get("message", "")
        message = sanitize_str(raw_message, 1000)

        try:
            rating = int(data.get("rating", 5))
            if rating < 1 or rating > 5:
                rating = 5
        except (ValueError, TypeError):
            rating = 5

        if not message:
            return jsonify({"error": "Feedback message cannot be empty"}), 400

        db = get_connection()
        cursor = db.cursor()

        sql = """
        INSERT INTO feedback (user_id, message, rating)
        VALUES (%s, %s, %s)
        """
        cursor.execute(sql, (user_id, message, rating))
        db.commit()

        cursor.close()
        db.close()

        return jsonify({
            "message": "Feedback submitted successfully"
        }), 201

    except Exception as e:
        logger.error(f"Submit feedback error: {e}", exc_info=True)
        return jsonify({
            "error": "Something went wrong. Please try again later."
        }), 500


# ==========================================
# 2. GET USER FEEDBACK (AUTHENTICATED)
# ==========================================
@feedback.route("/feedback/<int:user_id>", methods=["GET"])
@require_auth
def get_user_feedback(user_id):
    try:
        auth_user = request.user
        # Patient can only view their own feedback; doctors/admins can inspect any
        if auth_user.get("role") == "patient" and auth_user.get("user_id") != user_id:
            return jsonify({
                "error": "Unauthorized access",
                "message": "Access forbidden: cannot view other patients' feedback"
            }), 403

        db = get_connection()
        cursor = db.cursor(dictionary=True)

        sql = """
        SELECT id, user_id, message, rating, created_at
        FROM feedback
        WHERE user_id = %s
        ORDER BY created_at DESC
        """
        cursor.execute(sql, (user_id,))
        records = cursor.fetchall()

        cursor.close()
        db.close()

        return jsonify(records), 200

    except Exception as e:
        logger.error(f"Get feedback error: {e}", exc_info=True)
        return jsonify({
            "error": "Something went wrong. Please try again later."
        }), 500