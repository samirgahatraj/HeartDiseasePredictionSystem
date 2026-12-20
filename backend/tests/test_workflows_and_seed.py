"""End-to-end workflow and admin seed regression tests."""

from database import get_db_cursor
from admin import seed_default_admin
from werkzeug.security import check_password_hash


def test_seeded_admin_repairs_placeholder_hash(app):
    """Ensure seed_default_admin repairs an invalid/placeholder hash."""
    with get_db_cursor(commit=True) as cursor:
        cursor.execute(
            "UPDATE users SET password = %s WHERE email = 'admin@cardio.org'",
            ("scrypt:32768:8:1$k0J1...seeded...admin",),
        )

    seed_default_admin()

    with get_db_cursor(dictionary=True) as cursor:
        cursor.execute("SELECT password FROM users WHERE email = 'admin@cardio.org'")
        row = cursor.fetchone()
    assert row is not None
    assert check_password_hash(row["password"], "adminPassword123")


def test_patient_prediction_history_and_feedback_workflow(client, seeded_tokens):
    p1_headers = seeded_tokens["patient1"]["headers"]
    p1_id = seeded_tokens["patient1"]["id"]

    # Predict
    r_pred = client.post(
        "/predict",
        headers=p1_headers,
        json={
            "age": 35, "sex": 0, "cp": 2, "trestbps": 110, "chol": 170,
            "fbs": 0, "restecg": 0, "thalach": 175, "exang": 0,
            "oldpeak": 0.0, "slope": 2, "ca": 0, "thal": 2,
        },
    )
    assert r_pred.status_code == 200
    pred_body = r_pred.get_json()
    assert pred_body["prediction"] in {"Low Risk", "High Risk"}
    assert 0.0 <= pred_body["knn_probability"] <= 1.0
    assert 0.0 <= pred_body["svm_probability"] <= 1.0
    assert "screening aid only" in pred_body["disclaimer"].lower()

    # History contains newly saved prediction
    r_hist = client.get(f"/history/{p1_id}", headers=p1_headers)
    assert r_hist.status_code == 200
    assert len(r_hist.get_json()) >= 1

    # Feedback submit & read
    r_fb = client.post(
        "/feedback",
        headers=p1_headers,
        json={"message": "Clear calibrated screening summary.", "rating": 5},
    )
    assert r_fb.status_code == 201

    r_fb_list = client.get(f"/feedback/{p1_id}", headers=p1_headers)
    assert r_fb_list.status_code == 200
    assert any("Clear calibrated" in item["message"] for item in r_fb_list.get_json())


def test_admin_assignment_and_doctor_workflow(client, seeded_tokens):
    adm_headers = seeded_tokens["admin"]["headers"]
    d2_headers = seeded_tokens["doctor2"]["headers"]
    d2_id = seeded_tokens["doctor2"]["id"]
    p2_id = seeded_tokens["patient2"]["id"]

    # Initially Doctor 2 cannot see Patient 2
    assert client.get(f"/api/doctor/patients/{p2_id}", headers=d2_headers).status_code == 403

    # Patient 2 submits a prediction
    r_p2_pred = client.post(
        "/predict",
        headers=seeded_tokens["patient2"]["headers"],
        json={
            "age": 67, "sex": 1, "cp": 0, "trestbps": 160, "chol": 286,
            "fbs": 0, "restecg": 0, "thalach": 108, "exang": 1,
            "oldpeak": 2.5, "slope": 1, "ca": 2, "thal": 3,
        },
    )
    assert r_p2_pred.status_code == 200
    pred2_id = r_p2_pred.get_json()["id"]

    # Admin assigns Patient 2 to Doctor 2
    r_assign = client.post(
        "/api/admin/assignments",
        headers=adm_headers,
        json={"doctor_id": d2_id, "patient_id": p2_id},
    )
    assert r_assign.status_code == 201
    assign_id = r_assign.get_json()["id"]

    # Now Doctor 2 can view Patient 2, stats, predictions, notes, and report
    assert client.get("/api/doctor/dashboard-stats", headers=d2_headers).status_code == 200
    assert client.get(f"/api/doctor/patients/{p2_id}", headers=d2_headers).status_code == 200
    assert client.get(f"/api/doctor/reports/{pred2_id}", headers=d2_headers).status_code == 200
    assert client.get("/api/model-metrics", headers=d2_headers).status_code == 200

    # Admin removes assignment
    assert client.delete(f"/api/admin/assignments/{assign_id}", headers=adm_headers).status_code == 200
    assert client.get(f"/api/doctor/patients/{p2_id}", headers=d2_headers).status_code == 403
