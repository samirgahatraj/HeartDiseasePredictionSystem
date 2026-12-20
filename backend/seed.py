"""Database seeding utility for demo admin, doctor, patient, and assignment."""

import os
from werkzeug.security import generate_password_hash
from config import BASE_DIR  # noqa: F401 - ensures .env is loaded
from database import ensure_schema_migrations, get_db_cursor
from admin import seed_default_admin


def seed_demo_data() -> None:
    """Idempotently seed demo admin, patient, doctor, and assignment."""
    ensure_schema_migrations()
    seed_default_admin()

    patient_email = os.environ.get("SEED_PATIENT_EMAIL", "samir@gmail.com").strip().lower()
    patient_pw = os.environ.get("SEED_PATIENT_PASSWORD", "Patient@123").strip()
    doctor_code = os.environ.get("SEED_DOCTOR_ID", "DOC-2026-01").strip()
    doctor_email = os.environ.get("SEED_DOCTOR_EMAIL", "dr.samir@cardio.org").strip().lower()
    doctor_pw = os.environ.get("SEED_DOCTOR_PASSWORD", "doctorPassword123").strip()

    with get_db_cursor(dictionary=True, commit=True) as cursor:
        # 1. Demo Patient
        cursor.execute("SELECT id FROM users WHERE LOWER(email) = %s", (patient_email,))
        pat = cursor.fetchone()
        if not pat:
            cursor.execute(
                "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, 'patient')",
                ("Samir", patient_email, generate_password_hash(patient_pw)),
            )
            patient_id = cursor.lastrowid
        else:
            patient_id = pat["id"]

        # 2. Demo Doctor
        cursor.execute(
            "SELECT id FROM doctors WHERE LOWER(email) = %s OR LOWER(doctor_id) = %s",
            (doctor_email, doctor_code.lower()),
        )
        doc = cursor.fetchone()
        if not doc:
            cursor.execute(
                """
                INSERT INTO doctors (doctor_id, name, email, password, specialization, clinic_hospital, phone)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    doctor_code,
                    "Dr. Samir Sharma",
                    doctor_email,
                    generate_password_hash(doctor_pw),
                    "Cardiologist",
                    "Cardio Care Clinical Center",
                    "+977-9800000001",
                ),
            )
            doctor_id = cursor.lastrowid
        else:
            doctor_id = doc["id"]

        # 3. Demo Doctor-Patient Assignment
        cursor.execute(
            "SELECT id FROM doctor_patient_assignments WHERE doctor_id = %s AND patient_id = %s",
            (doctor_id, patient_id),
        )
        if not cursor.fetchone():
            cursor.execute(
                "SELECT id FROM users WHERE role = 'admin' LIMIT 1"
            )
            admin_row = cursor.fetchone()
            cursor.execute(
                """
                INSERT INTO doctor_patient_assignments (doctor_id, patient_id, assigned_by)
                VALUES (%s, %s, %s)
                """,
                (doctor_id, patient_id, admin_row["id"] if admin_row else None),
            )


if __name__ == "__main__":
    seed_demo_data()
    print("Database schema migrated and demo accounts seeded successfully.")
