# Automated & Verification Test Results

**Branch:** `instructor-review-fixes`  
**Verification Date:** 2026-12-20

---

## 1. Backend Automated Test Suite (`pytest`)

**Command:** `Set-Location backend; ..\venv\Scripts\pytest.exe`  
**Environment:** Python `3.14.7`, pytest `9.2.0`, isolated test MySQL database `heart_disease_test_db` bootstrapped directly from [database.sql](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/database/database.sql).  
**Result:** **24 passed in 3.78s** (0 failed, 0 skipped).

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
| `tests/test_validation.py` | `test_predict_rejects_nonsense_and_out_of_range_values` | PASSED |
| `tests/test_validation.py` | `test_registration_and_feedback_validation` | PASSED |
| `tests/test_validation.py` | `test_doctor_predictions_invalid_risk_filter` | PASSED |
| `tests/test_workflows_and_seed.py` | `test_seeded_admin_repairs_placeholder_hash` | PASSED |
| `tests/test_workflows_and_seed.py` | `test_patient_prediction_history_and_feedback_workflow` | PASSED |
| `tests/test_workflows_and_seed.py` | `test_admin_assignment_and_doctor_workflow` | PASSED |

---

## 2. Frontend Quality, Build & Dependency Audit

| Check | Command | Observed Result |
|---|---|---|
| **ESLint** | `npm run lint` (`eslint .`) | **Passed** — 0 errors, 0 warnings (resolved previous 5 errors and 3 warnings) |
| **Production Build** | `npm run build` (`vite build`) | **Passed** — 103 modules transformed cleanly (`built in 1.45s`) |
| **Dependency Audit** | `npm audit fix` followed by `npm audit --json` | **Passed** — **0 vulnerabilities** (`info: 0, low: 0, moderate: 0, high: 0, critical: 0`) |

---

## 3. Live Local Server Verification (HTTP)

Verified against running Flask backend (`http://127.0.0.1:5000`, `Debug mode: off`) and Vite dev server (`http://localhost:5173/`):
- `GET http://localhost:5173/` → `200`
- `GET http://127.0.0.1:5000/health` → `200 {"status": "ok"}`
- Patient (`samir@gmail.com`), Doctor (`dr.samir@cardio.org`), and Admin (`admin@cardio.org`) logins → `200` with signed PyJWT tokens
- `GET /api/model-metrics` (authenticated) → `200` returning nested CV metrics (`knn.accuracy.mean = 0.8309`)
- `GET /api/doctor/dashboard-stats` → `200` (scoped to assigned patients)
- `GET /api/admin/stats` → `200`
- `POST /predict` (unauthenticated) → `401`
- `POST /register` with `role="admin"` → `403`
- `POST /api/admin/register` (unauthenticated) → `401`
- `POST /api/doctor/register` (unauthenticated) → `401`

---

## 4. Remaining Environment Blocks (Recorded Honestly)

1. **Interactive Browser Automation & Screenshots:** Attempted via the `browser` subagent (`chrome_devtools` MCP). Blocked because Google Chrome remote debugging is not active on this workstation (`Could not find DevToolsActivePort for chrome at C:\Users\sahil\AppData\Local\Google\Chrome\User Data\DevToolsActivePort`). Interactive UI screenshots require enabling remote debugging at `chrome://inspect/#remote-debugging` in Chrome or capturing manually from `http://localhost:5173/`.
2. **Local Docker Container Build / Compose Verification:** `docker` is not installed on this Windows workstation (`docker not installed`), so [docker-compose.yml](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/docker-compose.yml), [backend/Dockerfile](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/backend/Dockerfile), and [frontend/Dockerfile](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/frontend/Dockerfile) were written and configured but not executed locally. External cloud deployment was intentionally omitted per project instructions.
