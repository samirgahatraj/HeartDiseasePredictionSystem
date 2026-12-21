"""Regression tests covering all security findings (S1-S7 and hardening)."""

import jwt
import pytest


VALID_PREDICTION_PAYLOAD = {
    "age": 67,
    "sex": 1,
    "cp": 0,
    "trestbps": 160,
    "chol": 286,
    "fbs": 0,
    "restecg": 0,
    "thalach": 108,
    "exang": 1,
    "oldpeak": 2.5,
    "slope": 1,
    "ca": 2,
    "thal": 3,
}


# ------------------------------------------------------------------
# S1: Public registration restricted to patient role
# ------------------------------------------------------------------
def test_s1_public_register_rejects_admin_and_doctor_roles(client):
    for role in ("admin", "doctor", "ADMIN"):
        res = client.post(
            "/register",
            json={
                "name": "Mallory",
                "email": f"mallory_{role.lower()}@evil.test",
                "password": "StrongPassword123",
                "role": role,
            },
        )
        assert res.status_code == 403


def test_s1_public_register_creates_patient_only(client):
    res = client.post(
        "/register",
        json={
            "name": "Alice Patient",
            "email": "alice_s1@patient.test",
            "password": "StrongPassword123",
        },
    )
    assert res.status_code == 201
    body = res.get_json()
    assert body["role"] == "patient"
    assert "token" in body


# ------------------------------------------------------------------
# S2: Admin registration requires authenticated admin
# ------------------------------------------------------------------
def test_s2_admin_register_requires_admin_auth(client, seeded_tokens):
    payload = {
        "name": "Eve Admin",
        "email": "eve_s2@evil.test",
        "password": "StrongPassword123",
    }
    # Unauthenticated -> 401
    r_anon = client.post("/api/admin/register", json=payload)
    assert r_anon.status_code == 401

    # Patient token -> 403
    r_pat = client.post(
        "/api/admin/register", json=payload, headers=seeded_tokens["patient1"]["headers"]
    )
    assert r_pat.status_code == 403

    # Doctor token -> 403
    r_doc = client.post(
        "/api/admin/register", json=payload, headers=seeded_tokens["doctor1"]["headers"]
    )
    assert r_doc.status_code == 403

    # Admin token -> 201
    r_adm = client.post(
        "/api/admin/register", json=payload, headers=seeded_tokens["admin"]["headers"]
    )
    assert r_adm.status_code == 201
    assert r_adm.get_json()["role"] == "admin"


# ------------------------------------------------------------------
# S3: Doctor registration is admin-only & doctor access is scoped
# ------------------------------------------------------------------
def test_s3_doctor_register_requires_admin(client, seeded_tokens):
    doc_payload = {
        "doctor_id": "X-UNAUTH-01",
        "name": "Fake Doc",
        "email": "fakedoc@evil.test",
        "password": "StrongPassword123",
        "specialization": "Cardiology",
        "clinic_hospital": "Test Clinic",
        "phone": "+977-9800000000",
    }
    assert client.post("/api/doctor/register", json=doc_payload).status_code == 401
    assert (
        client.post(
            "/api/doctor/register",
            json=doc_payload,
            headers=seeded_tokens["patient1"]["headers"],
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/doctor/register",
            json=doc_payload,
            headers=seeded_tokens["doctor1"]["headers"],
        ).status_code
        == 403
    )


def test_s3_doctor_only_sees_assigned_patients(client, seeded_tokens):
    d1_headers = seeded_tokens["doctor1"]["headers"]
    p1_id = seeded_tokens["patient1"]["id"]
    p2_id = seeded_tokens["patient2"]["id"]

    # Doctor 1 is assigned to Patient 1, NOT Patient 2
    r_list = client.get("/api/doctor/patients", headers=d1_headers)
    assert r_list.status_code == 200
    returned_ids = {p["id"] for p in r_list.get_json()}
    assert p1_id in returned_ids
    assert p2_id not in returned_ids

    # Doctor 1 CAN access Patient 1 details
    assert client.get(f"/api/doctor/patients/{p1_id}", headers=d1_headers).status_code == 200

    # Doctor 1 CANNOT access unassigned Patient 2 details, notes, history, or feedback
    assert client.get(f"/api/doctor/patients/{p2_id}", headers=d1_headers).status_code == 403
    assert client.get(f"/api/doctor/notes/{p2_id}", headers=d1_headers).status_code == 403
    assert client.get(f"/history/{p2_id}", headers=d1_headers).status_code == 403
    assert client.get(f"/feedback/{p2_id}", headers=d1_headers).status_code == 403


# ------------------------------------------------------------------
# S4: Doctor impersonation prevention in clinical notes
# ------------------------------------------------------------------
def test_s4_doctor_cannot_impersonate_another_doctor_on_note(client, seeded_tokens):
    d1_headers = seeded_tokens["doctor1"]["headers"]
    d2_id = seeded_tokens["doctor2"]["id"]
    p1_id = seeded_tokens["patient1"]["id"]
    p2_id = seeded_tokens["patient2"]["id"]

    # Spoofing doctor_id in body -> 403
    res_spoof = client.post(
        "/api/doctor/notes",
        headers=d1_headers,
        json={
            "doctor_id": d2_id,
            "patient_id": p1_id,
            "notes": "Stop all medication",
        },
    )
    assert res_spoof.status_code == 403

    # Posting note for unassigned patient -> 403
    res_unassigned = client.post(
        "/api/doctor/notes",
        headers=d1_headers,
        json={"patient_id": p2_id, "notes": "Unauthorized note"},
    )
    assert res_unassigned.status_code == 403

    # Valid note uses token's doctor_id automatically
    res_ok = client.post(
        "/api/doctor/notes",
        headers=d1_headers,
        json={"patient_id": p1_id, "notes": "Continue moderate exercise."},
    )
    assert res_ok.status_code == 201
    assert res_ok.get_json()["doctor_id"] == seeded_tokens["doctor1"]["id"]


# ------------------------------------------------------------------
# S5: /predict requires auth and cannot pollute another patient's history
# ------------------------------------------------------------------
def test_s5_predict_requires_auth_and_blocks_user_id_spoofing(client, seeded_tokens):
    # Unauthenticated -> 401
    r_anon = client.post("/predict", json={**VALID_PREDICTION_PAYLOAD, "user_id": 1})
    assert r_anon.status_code == 401

    # Patient 1 trying to save prediction for Patient 2 -> 403
    p1_headers = seeded_tokens["patient1"]["headers"]
    p2_id = seeded_tokens["patient2"]["id"]
    r_spoof = client.post(
        "/predict",
        headers=p1_headers,
        json={**VALID_PREDICTION_PAYLOAD, "user_id": p2_id},
    )
    assert r_spoof.status_code == 403

    # Patient 1 submitting without user_id -> 200 and saved to Patient 1
    r_ok = client.post("/predict", headers=p1_headers, json=VALID_PREDICTION_PAYLOAD)
    assert r_ok.status_code == 200
    body = r_ok.get_json()
    assert body["user_id"] == seeded_tokens["patient1"]["id"]
    assert body["saved"] is True


# ------------------------------------------------------------------
# S6: No hard-coded secrets & forged token rejected
# ------------------------------------------------------------------
def test_s6_missing_env_secrets_fail_fast(monkeypatch):
    import config

    monkeypatch.delenv("AUTH_SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        config.get_auth_secret()

    monkeypatch.delenv("DB_PASSWORD", raising=False)
    with pytest.raises(RuntimeError):
        config.get_db_config()


def test_s6_forged_token_with_old_default_key_is_rejected(client):
    old_default_secret = "cardio-secure-hmac-sha256-key-heart-disease-prediction-system-2026"
    forged = jwt.encode(
        {"sub": "admin:1", "user_id": 1, "role": "admin", "exp": 9999999999},
        old_default_secret,
        algorithm="HS256",
    )
    res = client.get("/api/admin/stats", headers={"Authorization": f"Bearer {forged}"})
    assert res.status_code == 401


# ------------------------------------------------------------------
# S7: Doctor/patient cross-table ID isolation & feedback RBAC
# ------------------------------------------------------------------
def test_s7_doctor_cannot_post_feedback_as_patient(client, seeded_tokens):
    p2_id = seeded_tokens["patient2"]["id"]
    res = client.post(
        "/feedback",
        headers=seeded_tokens["doctor1"]["headers"],
        json={"user_id": p2_id, "message": "forged feedback", "rating": 1},
    )
    assert res.status_code == 403


def test_s7_patient_cannot_read_other_patient_history_or_feedback(client, seeded_tokens):
    p1_headers = seeded_tokens["patient1"]["headers"]
    p2_id = seeded_tokens["patient2"]["id"]
    assert client.get(f"/history/{p2_id}", headers=p1_headers).status_code == 403
    assert client.get(f"/feedback/{p2_id}", headers=p1_headers).status_code == 403


# ------------------------------------------------------------------
# Hardening: CORS, SQLi, Rate Limit, No password hash leakage
# ------------------------------------------------------------------
def test_cors_blocks_untrusted_origin_and_allows_frontend(client):
    res_evil = client.options(
        "/login",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert res_evil.headers.get("Access-Control-Allow-Origin") != "https://evil.example"

    res_good = client.options(
        "/login",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert res_good.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"


def test_sql_injection_rejected(client):
    r1 = client.post(
        "/login",
        json={"email": "admin' OR '1'='1", "password": "' OR '1'='1", "role": "patient"},
    )
    assert r1.status_code == 401

    r2 = client.post(
        "/api/doctor/login",
        json={"email": "admin' OR '1'='1", "password": "' OR '1'='1"},
    )
    assert r2.status_code == 401


def test_login_rate_limiting(app, client):
    from limiter import limiter

    limiter.enabled = True
    limiter.reset()
    try:
        statuses = []
        for _ in range(12):
            r = client.post(
                "/login",
                json={"email": "nonexistent@test.org", "password": "wrongpassword"},
            )
            statuses.append(r.status_code)
        assert 429 in statuses
    finally:
        limiter.reset()
        limiter.enabled = False


def test_no_password_hash_in_admin_or_doctor_responses(client, seeded_tokens):
    r_users = client.get("/api/admin/users", headers=seeded_tokens["admin"]["headers"])
    assert r_users.status_code == 200
    body = r_users.get_json()
    for u in body["users"]:
        assert "password" not in u
    for d in body["doctors"]:
        assert "password" not in d


def test_production_cors_and_security_headers(client, monkeypatch):
    import config

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    with pytest.raises(RuntimeError):
        config.get_cors_origins()

    monkeypatch.setenv("CORS_ORIGINS", "*")
    with pytest.raises(RuntimeError):
        config.get_cors_origins()

    res = client.get("/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
