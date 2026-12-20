"""Server-side input validation tests for prediction, auth, notes, and feedback."""

BASE_PREDICTION = {
    "age": 54,
    "sex": 1,
    "cp": 2,
    "trestbps": 130,
    "chol": 240,
    "fbs": 0,
    "restecg": 0,
    "thalach": 155,
    "exang": 0,
    "oldpeak": 1.0,
    "slope": 2,
    "ca": 0,
    "thal": 2,
}


def test_predict_rejects_nonsense_and_out_of_range_values(client, seeded_tokens):
    headers = seeded_tokens["patient1"]["headers"]

    # Non-numeric age
    r1 = client.post("/predict", headers=headers, json={**BASE_PREDICTION, "age": "abc"})
    assert r1.status_code == 400

    # Negative cholesterol
    r2 = client.post("/predict", headers=headers, json={**BASE_PREDICTION, "chol": -5000})
    assert r2.status_code == 400

    # Out-of-bounds blood pressure
    r3 = client.post("/predict", headers=headers, json={**BASE_PREDICTION, "trestbps": 99999})
    assert r3.status_code == 400

    # Missing-value codes in heart.csv (ca=4, thal=0) must be rejected
    r4 = client.post("/predict", headers=headers, json={**BASE_PREDICTION, "ca": 4})
    assert r4.status_code == 400

    r5 = client.post("/predict", headers=headers, json={**BASE_PREDICTION, "thal": 0})
    assert r5.status_code == 400

    # Missing required feature
    incomplete = dict(BASE_PREDICTION)
    del incomplete["oldpeak"]
    r6 = client.post("/predict", headers=headers, json=incomplete)
    assert r6.status_code == 400

    # Boolean passed for binary/numeric field
    r7 = client.post("/predict", headers=headers, json={**BASE_PREDICTION, "sex": True})
    assert r7.status_code == 400


def test_registration_and_feedback_validation(client, seeded_tokens):
    # Short password (<8 chars)
    r_pw = client.post(
        "/register",
        json={"name": "Bob", "email": "bob@val.test", "password": "12345"},
    )
    assert r_pw.status_code == 400

    # Invalid email
    r_email = client.post(
        "/register",
        json={"name": "Bob", "email": "not-an-email", "password": "Password123!"},
    )
    assert r_email.status_code == 400

    # Feedback invalid rating (0, 6, boolean) and empty message
    p1_headers = seeded_tokens["patient1"]["headers"]
    assert (
        client.post(
            "/feedback",
            headers=p1_headers,
            json={"message": "Valid text", "rating": 0},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/feedback",
            headers=p1_headers,
            json={"message": "Valid text", "rating": 6},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/feedback",
            headers=p1_headers,
            json={"message": "", "rating": 5},
        ).status_code
        == 400
    )


def test_doctor_predictions_invalid_risk_filter(client, seeded_tokens):
    res = client.get(
        "/api/doctor/predictions?risk=invalid_filter",
        headers=seeded_tokens["doctor1"]["headers"],
    )
    assert res.status_code == 400
