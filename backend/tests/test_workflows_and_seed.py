"""End-to-end workflow, production vs demo seeding, and calibrated output tests."""

import pytest
from werkzeug.security import check_password_hash
from admin import seed_default_admin
from database import get_db_cursor
from seed import seed_demo_data


def test_demo_seeding_blocked_in_production(monkeypatch):
    """Ensure demo account seeding is disabled in production."""
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SEED_DEMO_ACCOUNTS", "true")
    with pytest.raises(RuntimeError):
        seed_demo_data(force_demo=True)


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

    # Predict: verify calibrated individual probabilities and OR rule, NO combined confidence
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
    assert "confidence" not in pred_body
    assert "consensus_probability" not in pred_body
    assert 0.0 <= pred_body["knn_probability"] <= 1.0
    assert 0.0 <= pred_body["svm_probability"] <= 1.0
    assert "or consensus" in pred_body["classification_rule"].lower()
    assert "screening aid only" in pred_body["disclaimer"].lower()

    # History contains newly saved calibrated prediction without legacy confidence
    r_hist = client.get(f"/history/{p1_id}", headers=p1_headers)
    assert r_hist.status_code == 200
    hist_items = r_hist.get_json()
    assert len(hist_items) >= 1
    assert "confidence" not in hist_items[0]
    assert hist_items[0]["is_legacy_record"] is False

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


def test_legacy_record_hides_fabricated_confidence(client, seeded_tokens):
    """Pre-calibration legacy rows must not expose fabricated confidence and are flagged legacy."""
    p1_id = seeded_tokens["patient1"]["id"]
    p1_headers = seeded_tokens["patient1"]["headers"]
    d1_headers = seeded_tokens["doctor1"]["headers"]

    with get_db_cursor(commit=True) as cursor:
        cursor.execute(
            """
            INSERT INTO predictions
            (user_id, age, sex, cp, trestbps, chol, fbs, restecg, thalach, exang,
             oldpeak, slope, ca, thal, knn_prediction, svm_prediction, prediction,
             knn_probability, svm_probability, consensus_probability, confidence)
            VALUES (%s, 60, 1, 0, 140, 250, 0, 0, 130, 1, 1.5, 1, 1, 3,
                    'Heart Disease', 'Heart Disease', 'High Risk', NULL, NULL, NULL, '90%')
            """,
            (p1_id,),
        )
        legacy_id = cursor.lastrowid

    r_hist = client.get(f"/history/{p1_id}", headers=p1_headers)
    assert r_hist.status_code == 200
    legacy_rows = [r for r in r_hist.get_json() if r["id"] == legacy_id]
    assert len(legacy_rows) == 1
    assert "confidence" not in legacy_rows[0]
    assert legacy_rows[0]["is_legacy_record"] is True

    r_rep = client.get(f"/api/doctor/reports/{legacy_id}", headers=d1_headers)
    assert r_rep.status_code == 200
    rep_pred = r_rep.get_json()["prediction"]
    assert "confidence" not in rep_pred
    assert rep_pred["is_legacy_record"] is True


def test_admin_assignment_and_doctor_workflow(client, seeded_tokens):
    adm_headers = seeded_tokens["admin"]["headers"]
    d2_headers = seeded_tokens["doctor2"]["headers"]
    d2_id = seeded_tokens["doctor2"]["id"]
    p2_id = seeded_tokens["patient2"]["id"]

    assert client.get(f"/api/doctor/patients/{p2_id}", headers=d2_headers).status_code == 403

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

    r_assign = client.post(
        "/api/admin/assignments",
        headers=adm_headers,
        json={"doctor_id": d2_id, "patient_id": p2_id},
    )
    assert r_assign.status_code == 201
    assign_id = r_assign.get_json()["id"]

    assert client.get("/api/doctor/dashboard-stats", headers=d2_headers).status_code == 200
    assert client.get(f"/api/doctor/patients/{p2_id}", headers=d2_headers).status_code == 200
    assert client.get(f"/api/doctor/reports/{pred2_id}", headers=d2_headers).status_code == 200
    assert client.get("/api/model-metrics", headers=d2_headers).status_code == 200

    assert client.delete(f"/api/admin/assignments/{assign_id}", headers=adm_headers).status_code == 200
    assert client.get(f"/api/doctor/patients/{p2_id}", headers=d2_headers).status_code == 403


def test_api_prefixed_routes_mirror_core_endpoints(client, seeded_tokens):
    """Verify /api/* prefixed routes used behind Nginx SPA reverse proxy."""
    assert client.get("/api/health").status_code == 200
    p1_headers = seeded_tokens["patient1"]["headers"]
    p1_id = seeded_tokens["patient1"]["id"]

    r_pred = client.post(
        "/api/predict",
        headers=p1_headers,
        json={
            "age": 54, "sex": 1, "cp": 2, "trestbps": 130, "chol": 240,
            "fbs": 0, "restecg": 0, "thalach": 155, "exang": 0,
            "oldpeak": 1.0, "slope": 2, "ca": 0, "thal": 2,
        },
    )
    assert r_pred.status_code == 200
    assert client.get(f"/api/history/{p1_id}", headers=p1_headers).status_code == 200
    assert (
        client.post(
            "/api/feedback",
            headers=p1_headers,
            json={"message": "API prefix test.", "rating": 4},
        ).status_code
        == 201
    )
    assert client.get(f"/api/feedback/{p1_id}", headers=p1_headers).status_code == 200
