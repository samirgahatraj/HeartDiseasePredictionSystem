from flask import Blueprint, request, jsonify
from database import get_connection


feedback = Blueprint("feedback", __name__)


@feedback.route("/feedback", methods=["POST"])
def submit_feedback():

    data = request.json

    user_id = data["user_id"]
    message = data["message"]
    rating = data["rating"]


    db = get_connection()

    cursor = db.cursor()


    sql = """
    INSERT INTO feedback
    (
    user_id,
    message,
    rating
    )

    VALUES (%s,%s,%s)
    """


    cursor.execute(
        sql,
        (
            user_id,
            message,
            rating
        )
    )


    db.commit()


    cursor.close()
    db.close()


    return jsonify({

        "message":"Feedback submitted successfully"

    })