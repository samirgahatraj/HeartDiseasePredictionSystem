# Implementation Plan — Instructor Review Fixes

**Branch:** `instructor-review-fixes`  
**Base Commit:** `d3cfb63`  
**Reference Issue:** [samirgahatraj/HeartDiseasePredictionSystem#1](https://github.com/samirgahatraj/HeartDiseasePredictionSystem/issues/1)

---

## Phase 1: Project Audit Summary

### Observed Vulnerabilities & Gaps
1. **Security (`backend/auth.py`, `backend/admin.py`, `backend/doctor.py`, `backend/app.py`, `backend/feedback.py`, `backend/security.py`, `backend/database.py`)**:
   - **S1**: `POST /register` accepts `"role"` from client JSON and allows `"admin"` creation.
   - **S2**: `POST /api/admin/register` has no authentication or `@require_role("admin")` decorator.
   - **S3**: `POST /api/doctor/register` is public and immediately returns a doctor token; doctor endpoints return all patients rather than assigned patients.
   - **S4**: `POST /api/doctor/notes` reads `doctor_id` from request body instead of `request.user["user_id"]`.
   - **S5**: `POST /predict` has no authentication decorator and accepts `user_id` from request body; frontend pages (`Prediction.jsx`, `History.jsx`, `Dashboard.jsx`, `Feedback.jsx`) fall back to `localStorage.getItem("user_id") || "1"`.
   - **S6**: Hard-coded `AUTH_SECRET_KEY` fallback in `backend/security.py` and hard-coded MySQL password fallback in `backend/database.py`.
   - **S7**: `doctors.id` and `users.id` are separate auto-increment sequences mapped into the same `user_id` token claim without consistent role-exclusive checks (e.g., doctor tokens can call `POST /feedback` with arbitrary `user_id`).
   - **Hardening**: Wildcard `CORS(app)`, `debug=True` in `app.py`, minimum 6-char passwords instead of 8, no login rate limiting, hand-rolled HMAC token instead of `PyJWT`, no frontend 401 redirect interceptor, unpooled DB connections leaking on errors.
2. **Input Validation (`backend/app.py`, `backend/feedback.py`, `backend/doctor.py`, `backend/auth.py`, `backend/admin.py`)**:
   - `safe_float` / `safe_int` silently replace `"abc"` or out-of-range values (`chol: -5000`, `trestbps: 99999`) with defaults instead of returning `400 Bad Request`.
   - `POST /feedback` silently coerces invalid ratings to `5`.
   - No centralized validation module for biomarkers, auth, notes, or feedback.
3. **Machine Learning (`ml_model/train.py`, `ml_model/test_model.py`, `ml_model/dataset/heart.csv`, `backend/app.py`)**:
   - `heart.csv` has 303 rows with 1 exact duplicate (`rows 163–164`), 5 rows with `ca = 4` (missing code), and 2 rows with `thal = 0` (missing code).
   - Categorical variables (`cp`, `restecg`, `slope`, `ca`, `thal`) are scaled numerically instead of one-hot encoded inside a `ColumnTransformer`.
   - Evaluation used a single 80/20 split (61 rows) without cross-validation, ROC-AUC, specificity, confusion matrices, or leakage-free hyperparameter tuning.
   - `backend/app.py` computes clamped confidence scores (`85–96%`, `65–80%`, fallback `90%`) rather than calibrated model probabilities.
   - `ml_model/test_model.py` assumes `1 = disease`, whereas in `heart.csv` `0 = Heart Disease` and `1 = No Heart Disease`; `README.md` feature encodings for `thal` and `slope` do not match `heart.csv`.
   - Duplicate `.pkl` artifacts exist in both `backend/` and `ml_model/`, plus unused `ml_model/heart_model.pkl`.
4. **Project Quality, Testing & CI/CD**:
   - Missing `requirements.txt` and `.env.example`.
   - `database/database.sql` had a placeholder admin hash (locally modified in working tree) and lacks `doctor_patient_assignments`, seeded demo patient, and seeded demo doctor.
   - `frontend` `npm run lint` fails with 5 errors and 3 warnings; `npm audit` reports vulnerabilities; API base URL is hard-coded across ~20 frontend calls.
   - Committed `.continue/`, `frontend/src/pages/.gitignore`, and Vite boilerplate `frontend/README.md` need cleanup.
   - Backend tests are ad-hoc scripts (`test_*.py`) rather than an isolated `pytest` suite.
   - No GitHub Actions CI workflow or Docker Compose deployment setup.

---

## Phase 2: Security Corrections
1. Install `PyJWT`, `python-dotenv`, `Flask-Limiter`, `pytest` and create pinned `requirements.txt`.
2. **`backend/database.py`**: Use `MySQLConnectionPool` + `@contextmanager` connection/cursor helpers; require `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` from environment variables (fail fast if missing).
3. **`backend/security.py`**: Require `AUTH_SECRET_KEY` from environment (fail fast if missing); replace hand-rolled HMAC token with `PyJWT` (`HS256`, `exp`, `iat`, `sub`, `user_id`, `role`, `email`, `name`); enforce minimum 8-character password policy.
4. **`backend/auth.py`**:
   - Restrict `POST /register` strictly to `role = "patient"` (reject any explicit non-patient role with `403`, never trust client role).
   - Rate-limit `/login` and `/api/doctor/login` with `Flask-Limiter`.
5. **`backend/admin.py`**:
   - Protect `POST /api/admin/register` with `@require_role("admin")`.
   - Add admin endpoints to list/manage doctor-patient assignments (`GET/POST/DELETE /api/admin/assignments`) and doctor provisioning.
   - Fix `seed_default_admin()` (and safe schema/seed bootstrap) so fresh databases always have a working seeded admin, demo doctor, demo patient, and default assignment without placeholder hash collisions.
6. **`backend/doctor.py`**:
   - Protect `POST /api/doctor/register` with `@require_role("admin")` (only administrators can create doctor accounts).
   - Enforce doctor-patient assignment scope across `dashboard-stats`, `patients`, `patients/<id>`, `predictions`, `notes`, `notes/<id>`, and `reports/<id>` (doctors only see/manage assigned patients; unassigned access returns `403`).
   - Prevent doctor impersonation in `POST /api/doctor/notes` by requiring `@require_role("doctor")`, taking `doctor_id` solely from `request.user["user_id"]`, rejecting mismatched `doctor_id` in body with `403`, and verifying patient assignment.
7. **`backend/app.py` & `backend/feedback.py`**:
   - Protect `POST /predict` with `@require_auth` / `@require_role("patient")` (or assigned patient for doctor), derive `user_id` strictly from `request.user`, reject spoofed `user_id` with `403`.
   - Restrict `POST /feedback` to `@require_role("patient")` using token `user_id` (preventing S7 doctor-token cross-table user spoofing).
   - Enforce role + assignment checks on `GET /history/<user_id>` and `GET /feedback/<user_id>`.
   - Restrict `CORS` to `CORS_ORIGINS` env var; disable `debug=True` by default (`FLASK_DEBUG=false`).
8. **Frontend Auth & Hardening**:
   - Create `frontend/src/api/client.js` using `import.meta.env.VITE_API_URL` with Bearer request interceptor and 401 auto-logout/redirect response interceptor.
   - Remove all `user_id || "1"` fallbacks and `doctor_id` body spoofing from `Prediction.jsx`, `History.jsx`, `Dashboard.jsx`, `Feedback.jsx`, `PatientDetails.jsx`, `DoctorReports.jsx`.
   - Restrict `/doctor/register` to admin provisioning and add doctor creation + patient assignment controls to `AdminDashboard.jsx`.

---

## Phase 3: Input Validation
1. Create `backend/validation.py` with strict validators for:
   - All 13 clinical biomarkers (required presence, non-bool numeric checks, finite values, clinical bounds, categorical membership `ca in {0,1,2,3}`, `thal in {1,2,3}`, `cp in {0,1,2,3}`, `slope in {0,1,2}`, `restecg in {0,1,2}`, binary `{0,1}`).
   - Auth, registration, doctor provisioning, clinical notes, feedback (`rating` strictly integer `1..5`), and search/filter query parameters.
2. Integrate `validation.py` across all blueprints (`app.py`, `auth.py`, `admin.py`, `doctor.py`, `feedback.py`) with uniform `400 Bad Request` JSON responses.

---

## Phase 4: Machine Learning Pipeline & Evaluation
1. Audit and clean `ml_model/dataset/heart.csv` inside `ml_model/train.py`:
   - Drop exact duplicate row (303 → 302 rows).
   - Convert missing-value codes (`ca == 4`, `thal == 0`) to `NaN` for zero-leakage imputation inside `ColumnTransformer`.
2. Build `ColumnTransformer` + `Pipeline`:
   - Numerical (`age`, `trestbps`, `chol`, `thalach`, `oldpeak`): `SimpleImputer(median)` + `StandardScaler`.
   - Binary (`sex`, `fbs`, `exang`): `SimpleImputer(most_frequent)`.
   - Multi-class categorical (`cp`, `restecg`, `slope`, `ca`, `thal`): `SimpleImputer(most_frequent)` + `OneHotEncoder(handle_unknown="ignore", sparse_output=False)`.
3. Implement Stratified 10-Fold Cross-Validation with nested `GridSearchCV` (inner 5-fold CV) for **KNN** and **SVM** (`CalibratedClassifierCV` for calibrated probabilities), plus a Logistic Regression baseline comparison.
4. Compute and export mean ± std across outer folds for Accuracy, Precision, Recall (Sensitivity on disease class `target=0`), Specificity, F1-score, ROC-AUC, confusion matrices, and the dual-model safety-consensus ("either model flags disease") rule.
5. Generate matplotlib comparison charts (CV metrics, ROC curves, confusion matrices) under `ml_model/reports/`.
6. Save canonical trained calibrated pipelines to `ml_model/artifacts/knn_pipeline.joblib`, `ml_model/artifacts/svm_pipeline.joblib`, and `ml_model/artifacts/evaluation_metrics.json`; remove redundant `.pkl` files and unused `heart_model.pkl`.
7. Update `backend/app.py` to load the single canonical pipelines and return genuine calibrated probabilities + consensus probability, and update `Prediction.jsx`, `History.jsx`, `DoctorDashboard.jsx`, `DoctorReports.jsx` to display calibrated probabilities and add the clinical screening disclaimer.
8. Fix `ml_model/test_model.py` label coding and pipeline usage.

---

## Phase 5: Project Quality & Cleanup
1. Create `requirements.txt` (pinned) and `.env.example`.
2. Update `database/database.sql` with `doctor_patient_assignments`, corrected schema, and valid seeded admin, demo doctor, demo patient, and default assignment.
3. Resolve all 5 ESLint errors and 3 warnings in `frontend/src/pages/` and run `npm audit fix` (documenting any residual dependency status).
4. Remove `.continue/`, `frontend/src/pages/.gitignore`, and `frontend/README.md`.
5. Update `README.md` with accurate ML results, dataset coding documentation, security architecture, and reproducible setup steps.

---

## Phase 6: Automated Testing
1. Replace ad-hoc `backend/test_*.py` scripts with a `pytest` test suite in `backend/tests/` using `app.test_client()` and an isolated test database (`heart_disease_test_db` configured in `conftest.py`).
2. Add comprehensive tests for S1–S7, CORS, rate limiting, input validation, ML preprocessing & pipeline prediction, admin seeding, doctor-patient assignments, and full API workflows.
3. Run `pytest` and resolve any failures.

---

## Phase 7: CI/CD & Deployment
1. Add `.github/workflows/ci.yml` automating frontend lint, build, audit, and backend `pytest` against a MySQL 8 service container.
2. Add `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, and `docker-compose.yml` configured via environment variables.

---

## Phase 8 & 9: Browser Verification & Final Deliverables
1. Start MySQL, Flask backend, and Vite frontend; exercise Patient, Doctor, and Admin workflows end-to-end via browser automation and capture screenshots.
2. Finalize `INSTRUCTOR_REVIEW_RESOLUTION.md`, `TEST_RESULTS.md`, `ML_EVALUATION_REPORT.md`, and `README.md`, ensuring all evidence matches directly observed outputs.
