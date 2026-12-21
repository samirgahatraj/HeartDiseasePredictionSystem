# Automated & Verification Test Results

**Branch:** `main`  
**Verification Date:** 2026-12-21

---

## 1. Backend Automated Test Suite (`pytest`)

**Command:** `Set-Location backend; ..\venv\Scripts\pytest.exe`  
**Environment:** Python `3.14.7`, pytest `9.2.0`, isolated test MySQL database `heart_disease_test_db` bootstrapped directly from pure-DDL [database.sql](database/database.sql).  
**Result:** **27 passed in 5.77s** (0 failed, 0 skipped).

| Test File | Test Case | Outcome |
|---|---|---|
| `tests/test_ml_pipeline.py` | `test_dataset_cleaning_removes_duplicate_and_marks_missing_codes` | PASSED |
| `tests/test_ml_pipeline.py` | `test_saved_pipelines_predict_calibrated_probabilities` | PASSED |
| `tests/test_ml_pipeline.py` | `test_evaluation_metrics_report_cv_mean_std_and_confusion_matrices` | PASSED |
| `tests/test_security_regressions.py` | `test_s1_public_register_rejects_admin_and_doctor_roles` | PASSED |
| `tests/test_security_regressions.py` | `test_s1_public_register_creates_patient_only` | PASSED |
| `tests/test_security_regressions.py` | `test_s2_admin_register_requires_admin_auth` | PASSED |
| `tests/test_security_regressions.py` | `test_s3_doctor_register_requires_admin` | PASSED |
| `tests/test_security_regressions.py` | `test_s3_doctor_only_sees_assigned_patients` | PASSED |
| `tests/test_security_regressions.py` | `test_s4_doctor_cannot_impersonate_another_doctor_on_note` | PASSED |
| `tests/test_security_regressions.py` | `test_s5_predict_requires_auth_and_blocks_user_id_spoofing` | PASSED |
| `tests/test_security_regressions.py` | `test_s6_missing_env_secrets_fail_fast` | PASSED |
| `tests/test_security_regressions.py` | `test_s6_forged_token_with_old_default_key_is_rejected` | PASSED |
| `tests/test_security_regressions.py` | `test_s7_doctor_cannot_post_feedback_as_patient` | PASSED |
| `tests/test_security_regressions.py` | `test_s7_patient_cannot_read_other_patient_history_or_feedback` | PASSED |
| `tests/test_security_regressions.py` | `test_cors_blocks_untrusted_origin_and_allows_frontend` | PASSED |
| `tests/test_security_regressions.py` | `test_sql_injection_rejected` | PASSED |
| `tests/test_security_regressions.py` | `test_login_rate_limiting` | PASSED |
| `tests/test_security_regressions.py` | `test_no_password_hash_in_admin_or_doctor_responses` | PASSED |
| `tests/test_security_regressions.py` | `test_production_cors_and_security_headers` | PASSED |
| `tests/test_validation.py` | `test_predict_rejects_nonsense_and_out_of_range_values` | PASSED |
| `tests/test_validation.py` | `test_registration_and_feedback_validation` | PASSED |
| `tests/test_validation.py` | `test_doctor_predictions_invalid_risk_filter` | PASSED |
| `tests/test_workflows_and_seed.py` | `test_demo_seeding_blocked_in_production` | PASSED |
| `tests/test_workflows_and_seed.py` | `test_seeded_admin_repairs_placeholder_hash` | PASSED |
| `tests/test_workflows_and_seed.py` | `test_patient_prediction_history_and_feedback_workflow` | PASSED |
| `tests/test_workflows_and_seed.py` | `test_legacy_record_hides_fabricated_confidence` | PASSED |
| `tests/test_workflows_and_seed.py` | `test_admin_assignment_and_doctor_workflow` | PASSED |

---

## 2. Frontend Quality, Build & Dependency Audit

| Check | Command | Observed Result |
|---|---|---|
| **ESLint** | `npm run lint` (`eslint .`) | **Passed** — 0 errors, 0 warnings |
| **Production Build** | `npm run build` (`vite build`) | **Passed** — 102 modules transformed cleanly |
| **Dependency Audit** | `npm audit --audit-level=high` | **Passed** — **0 vulnerabilities** |

---

## 3. Headless Browser End-to-End Verification & Screenshots (Playwright + Edge)

Executed end-to-end against live Vite frontend (`http://localhost:5173`) and Flask backend (`http://127.0.0.1:5000`) backed by MySQL:
- **Console errors:** `[]` (0 errors)
- **Uncaught page errors:** `[]` (0 errors)
- **Failed HTTP responses (>= 400):** `[]` (0 errors)

Captured screenshots in `docs/screenshots/`:
1. [01_login_page.png](docs/screenshots/01_login_page.png) — Role-switched Login portal (demo autofill disabled by default)
2. [02_patient_dashboard.png](docs/screenshots/02_patient_dashboard.png) — Patient overview dashboard
3. [03_patient_prediction_calibrated.png](docs/screenshots/03_patient_prediction_calibrated.png) — Screening form, individual calibrated KNN/SVM probabilities, HIGH RISK outcome, OR-rule explanation, and medical disclaimer
4. [04_patient_history.png](docs/screenshots/04_patient_history.png) — Assessment history showing calibrated `KNN: 95.0% · SVM: 97.2%` and `Legacy (pre-calibration)` labels (fabricated legacy percentages hidden)
5. [05_patient_feedback.png](docs/screenshots/05_patient_feedback.png) — Patient feedback submission & history
6. [06_doctor_dashboard_metrics.png](docs/screenshots/06_doctor_dashboard_metrics.png) — Doctor KPIs and Nested 10-Fold CV performance matrix
7. [07_doctor_patient_list.png](docs/screenshots/07_doctor_patient_list.png) — Doctor assigned-patient directory
8. [08_doctor_patient_details.png](docs/screenshots/08_doctor_patient_details.png) — Assigned patient chart and physician clinical remark creation
9. [09_doctor_clinical_report.png](docs/screenshots/09_doctor_clinical_report.png) — Printable diagnostic report with individual calibrated probabilities and OR-rule summary
10. [10_admin_dashboard.png](docs/screenshots/10_admin_dashboard.png) — Admin security console with doctor provisioning and patient assignment management

---

## 4. Remaining Environment / Approval Blocks (Recorded Honestly)

1. **Local Docker Compose Execution:** `docker` is not installed on this Windows workstation (`docker not installed`), so `docker compose up --build` could not be run locally. An automated `docker-compose-verify` job has been added to [.github/workflows/ci.yml](.github/workflows/ci.yml) to verify a fresh production-mode Docker Compose installation and all 3 user roles on GitHub Actions `ubuntu-latest` runners upon push.
2. **External Cloud Deployment:** Not yet executed — awaiting user approval and target deployment platform/credentials (e.g., Render, Railway, Fly.io, or VPS).
