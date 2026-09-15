import joblib
import numpy as np


model = joblib.load("knn_model.pkl")

scaler = joblib.load("scaler.pkl")


patient = np.array([
63,
1,
3,
145,
233,
1,
0,
150,
0,
2.3,
0,
0,
1
]).reshape(1,-1)


patient = scaler.transform(patient)


prediction = model.predict(patient)


if prediction[0] == 1:
    print("Heart Disease Risk Detected")
else:
    print("No Heart Disease Risk")