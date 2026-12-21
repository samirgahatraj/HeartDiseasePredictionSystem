"""Database seeding utility separating production admin bootstrap from dev demo accounts."""

import argparse
import os
from werkzeug.security import generate_password_hash
from config import is_demo_seeding_enabled, is_production
from database import ensure_schema_migrations, get_db_cursor
from admin import seed_default_admin


def seed_demo_data(force_demo: bool = False) -> None:
    """Seed demo patient, doctor, and assignment ONLY in non-production environments."""
    if is_production():
        raise RuntimeError(
            "Demo account seeding is strictly disabled when APP_ENV=production."
        )
    if not force_demo and not is_demo_seeding_enabled():
        raise RuntimeError(
            "Demo seeding is disabled by default. Set SEED_DEMO_ACCOUNTS=true "
            "or pass --demo in a non-production environment."
        )

    ensure_schema_migrations()
    seed_default_admin()

    patient_email = os.environ.get("SEED_PATIENT_EMAIL", "samir@gmail.com").strip().lower()
    patient_pw = os.environ.get("SEED_PATIENT_PASSWORD", "Patient@123").strip()
    doctor_code = os.environ.get("SEED_DOCTOR_ID", "DOC-2026-01").strip()
    doctor_email = os.environ.get("SEED_DOCTOR_EMAIL", "dr.samir@cardio.org").strip().lower()
    doctor_pw = os.environ.get("SEED_DOCTOR_PASSWORD", "doctorPassword123").strip()

    with get_db_cursor(dictionary=True, commit=True) as cursor:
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

        cursor.execute(
            "SELECT id FROM doctor_patient_assignments WHERE doctor_id = %s AND patient_id = %s",
            (doctor_id, patient_id),
        )
        if not cursor.fetchone():
            cursor.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1")
            admin_row = cursor.fetchone()
            cursor.execute(
                """
                INSERT INTO doctor_patient_assignments (doctor_id, patient_id, assigned_by)
                VALUES (%s, %s, %s)
                """,
                (doctor_id, patient_id, admin_row["id"] if admin_row else None),
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Database bootstrap and optional demo seeder.")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Also seed demo patient/doctor accounts (disabled in APP_ENV=production).",
    )
    args = parser.parse_args()

    ensure_schema_migrations()
    seed_default_admin()
    if args.demo or is_demo_seeding_enabled():
        seed_demo_data(force_demo=args.demo)
        print("Schema migrated, admin checked, and demo accounts seeded (non-production).")
    else:
        print("Production schema migrated and environment-configured admin checked (demo accounts disabled).")


if __name__ == "__main__":
    main()
