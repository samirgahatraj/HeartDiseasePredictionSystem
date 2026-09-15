from flask import Blueprint, request, jsonify
from database import get_connection
from werkzeug.security import generate_password_hash, check_password_hash


auth = Blueprint("auth", __name__)


# =========================
# USER REGISTRATION
# =========================

@auth.route("/register", methods=["POST"])
def register():

    data = request.json

    name = data["name"]
    email = data["email"]
    password = generate_password_hash(data["password"])
    role = data.get("role", "patient")


    db = get_connection()

    cursor = db.cursor()


    sql = """
    INSERT INTO users
    (name, email, password, role)
    VALUES (%s, %s, %s, %s)
    """


    cursor.execute(
        sql,
        (name, email, password, role)
    )


    db.commit()


    cursor.close()
    db.close()


    return jsonify({
        "message": "User Registered Successfully"
    })



# =========================
# USER LOGIN
# =========================

@auth.route("/login", methods=["POST"])
def login():

    data = request.json

    email = data["email"]
    password = data["password"]


    db = get_connection()

    cursor = db.cursor(dictionary=True)


    cursor.execute(
        "SELECT * FROM users WHERE email=%s",
        (email,)
    )


    user = cursor.fetchone()


    cursor.close()
    db.close()



    if user and check_password_hash(user["password"], password):

        return jsonify({

            "message": "Login Successful",
            "user_id": user["id"],
            "name": user["name"],
            "role": user["role"]

        })


    else:

        return jsonify({

            "message": "Invalid Email or Password"

        }), 401