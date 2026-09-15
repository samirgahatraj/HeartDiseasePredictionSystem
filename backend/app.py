from feedback import feedback
from flask import Flask, request, jsonify
from flask_cors import CORS

from auth import auth
from database import get_connection

import joblib
import pandas as pd


app = Flask(__name__)

CORS(app)


# Register authentication routes
app.register_blueprint(auth)
app.register_blueprint(feedback)


# Load ML model

model = joblib.load("knn_model.pkl")

scaler = joblib.load("scaler.pkl")



@app.route("/predict", methods=["POST"])
def predict():

    try:

        data = request.json


        patient = pd.DataFrame([{

            "age": data["age"],
            "sex": data["sex"],
            "cp": data["cp"],
            "trestbps": data["trestbps"],
            "chol": data["chol"],
            "fbs": data["fbs"],
            "restecg": data["restecg"],
            "thalach": data["thalach"],
            "exang": data["exang"],
            "oldpeak": data["oldpeak"],
            "slope": data["slope"],
            "ca": data["ca"],
            "thal": data["thal"]

        }])


        patient_scaled = scaler.transform(patient)


        prediction = model.predict(patient_scaled)


        if prediction[0] == 1:

            result = "High Risk of Heart Disease"

        else:

            result = "Low Risk of Heart Disease"



        # Save prediction history into database

        db = get_connection()

        cursor = db.cursor()


        sql = """
        INSERT INTO predictions
        (
        user_id,
        age,
        sex,
        cp,
        trestbps,
        chol,
        thalach,
        prediction
        )

        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """


        cursor.execute(
            sql,
            (
                data["user_id"],
                data["age"],
                data["sex"],
                data["cp"],
                data["trestbps"],
                data["chol"],
                data["thalach"],
                result
            )
        )


        db.commit()


        cursor.close()

        db.close()



        return jsonify({

            "prediction": result,

            "message": "Prediction saved successfully"

        })


    except Exception as e:

        return jsonify({

            "error": str(e)

        })


    except Exception as e:

        return jsonify({

            "error": str(e)

        })


# ==========================
# Prediction History API
# ==========================

@app.route("/history/<int:user_id>", methods=["GET"])
def history(user_id):

    try:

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
        prediction,
        created_at

        FROM predictions

        WHERE user_id=%s

        ORDER BY created_at DESC
        """


        cursor.execute(sql, (user_id,))


        records = cursor.fetchall()


        cursor.close()
        db.close()


        return jsonify(records)


    except Exception as e:

        return jsonify({

            "error": str(e)

        })


# ==========================
# Start Flask Server
# ==========================

if __name__ == "__main__":

    app.run(debug=True)


# ==========================
# Prediction History API
# ==========================

@app.route("/history/<int:user_id>", methods=["GET"])
def history(user_id):

    try:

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
        prediction,
        created_at

        FROM predictions

        WHERE user_id=%s

        ORDER BY created_at DESC
        """


        cursor.execute(sql, (user_id,))


        records = cursor.fetchall()


        cursor.close()
        db.close()


        return jsonify(records)


    except Exception as e:

        return jsonify({

            "error": str(e)

        })


# ==========================
# Start Flask Server
# ==========================

if __name__ == "__main__":

    app.run(debug=True)