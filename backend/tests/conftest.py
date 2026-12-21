"""Pytest configuration and isolated MySQL test database fixtures."""

import os
import sys
from pathlib import Path
import mysql.connector
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Load .env before setting test overrides so DB_HOST/DB_USER/DB_PASSWORD are available
from dotenv import load_dotenv
load_dotenv(ROOT_DIR / ".env", override=False)

TEST_DB_NAME = os.environ.get("TEST_DB_NAME", "heart_disease_test_db")
os.environ["APP_ENV"] = "testing"
os.environ["DB_NAME"] = TEST_DB_NAME
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PORT", "3306")
os.environ.setdefault("DB_USER", "root")
os.environ.setdefault("AUTH_SECRET_KEY", "test-only-secret-key-at-least-32-chars-long")
os.environ["RATELIMIT_ENABLED"] = "true"
os.environ["SEED_ADMIN_EMAIL"] = "admin@cardio.org"
os.environ["SEED_ADMIN_PASSWORD"] = "adminPassword123"
os.environ["SEED_DEMO_ACCOUNTS"] = "false"


def _bootstrap_test_database() -> None:
    """Create a clean test database directly from database/database.sql."""
    sql_path = ROOT_DIR / "database" / "database.sql"
    raw_sql = sql_path.read_text(encoding="utf-8")
    # Rewrite database name to isolated test DB
    test_sql = raw_sql.replace("heart_disease_db", TEST_DB_NAME)

    conn = mysql.connector.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )
    cursor = conn.cursor()
    try:
        cursor.execute(f"DROP DATABASE IF EXISTS {TEST_DB_NAME}")
        # Execute statements separated by semicolon
        statements = [s.strip() for s in test_sql.split(";") if s.strip()]
        for stmt in statements:
            cursor.execute(stmt)
        conn.commit()
    finally:
        cursor.close()
        conn.close()


@pytest.fixture(scope="session")
def app():
    """Session-scoped Flask test app backed by an isolated test MySQL database."""
    _bootstrap_test_database()
    from database import reset_pool
    from app import create_app
    from limiter import limiter

    reset_pool()
    flask_app = create_app(run_db_init=True)
    flask_app.config["TESTING"] = True
    limiter.enabled = False
    yield flask_app

    # Tear down test database after session
    conn = mysql.connector.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )
    cur = conn.cursor()
    try:
        cur.execute(f"DROP DATABASE IF EXISTS {TEST_DB_NAME}")
        conn.commit()
    finally:
        cur.close()
        conn.close()


@pytest.fixture()
def client(app):
    """Flask test client."""
    return app.test_client()


@pytest.fixture(scope="session")
def seeded_tokens(app):
    """Verify production init has no demo accounts, then seed test/demo accounts explicitly."""
    from seed import seed_demo_data

    test_client = app.test_client()

    # Before explicit demo seeding, demo accounts must NOT exist
    assert (
        test_client.post(
            "/login",
            json={"email": "samir@gmail.com", "password": "Patient@123", "role": "patient"},
        ).status_code
        == 401
    )
    assert (
        test_client.post(
            "/api/doctor/login",
            json={"email": "dr.samir@cardio.org", "password": "doctorPassword123"},
        ).status_code
        == 401
    )

    # Explicitly seed demo accounts in testing environment
    seed_demo_data(force_demo=True)

    # Login seeded admin (provisioned from SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD)
    r_adm = test_client.post(
        "/login",
        json={"email": "admin@cardio.org", "password": "adminPassword123", "role": "admin"},
    )
    assert r_adm.status_code == 200, r_adm.get_json()
    admin_token = r_adm.get_json()["token"]

    # Login seeded demo patient (patient 1, assigned to doctor 1)
    r_p1 = test_client.post(
        "/login",
        json={"email": "samir@gmail.com", "password": "Patient@123", "role": "patient"},
    )
    assert r_p1.status_code == 200, r_p1.get_json()
    p1_data = r_p1.get_json()

    # Register second patient (unassigned to doctor 1)
    r_p2 = test_client.post(
        "/register",
        json={"name": "Patient Two", "email": "patient2@test.org", "password": "Password123!"},
    )
    assert r_p2.status_code == 201, r_p2.get_json()
    p2_data = r_p2.get_json()

    # Login seeded demo doctor (doctor 1)
    r_d1 = test_client.post(
        "/api/doctor/login",
        json={"email": "dr.samir@cardio.org", "password": "doctorPassword123"},
    )
    assert r_d1.status_code == 200, r_d1.get_json()
    d1_data = r_d1.get_json()

    # Admin provisions doctor 2
    r_d2_create = test_client.post(
        "/api/doctor/register",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "doctor_id": "DOC-TEST-02",
            "name": "Dr. Second Physician",
            "email": "dr.two@cardio.org",
            "password": "DoctorTwo123!",
            "specialization": "Cardiologist",
            "clinic_hospital": "General Heart Clinic",
            "phone": "+977-9800000099",
        },
    )
    assert r_d2_create.status_code == 201, r_d2_create.get_json()

    r_d2 = test_client.post(
        "/api/doctor/login",
        json={"email": "dr.two@cardio.org", "password": "DoctorTwo123!"},
    )
    assert r_d2.status_code == 200, r_d2.get_json()
    d2_data = r_d2.get_json()

    return {
        "admin": {"token": admin_token, "headers": {"Authorization": f"Bearer {admin_token}"}},
        "patient1": {
            "id": p1_data["user_id"],
            "token": p1_data["token"],
            "headers": {"Authorization": f"Bearer {p1_data['token']}"},
        },
        "patient2": {
            "id": p2_data["user_id"],
            "token": p2_data["token"],
            "headers": {"Authorization": f"Bearer {p2_data['token']}"},
        },
        "doctor1": {
            "id": d1_data["id"],
            "token": d1_data["token"],
            "headers": {"Authorization": f"Bearer {d1_data['token']}"},
        },
        "doctor2": {
            "id": d2_data["id"],
            "token": d2_data["token"],
            "headers": {"Authorization": f"Bearer {d2_data['token']}"},
        },
    }
