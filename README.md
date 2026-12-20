# Heart Disease Prediction System (CardioScan AI)

A full-stack, machine learning-driven clinical screening support application for cardiovascular risk assessment (MCA Major Project). The system combines **calibrated K-Nearest Neighbors (KNN)** and **Support Vector Machine (SVM)** scikit-learn pipelines inside a **Role-Based Access Control (RBAC)** web platform supporting **Patients**, **Assigned Physicians**, and **Clinic Administrators**.

> **Medical Disclaimer:** This application is a **clinical screening aid only and does not constitute a medical diagnosis**. All results should be reviewed by a qualified healthcare professional.

---

## Key Architecture & Features

- **Frontend:** React 19 + Vite ([client.js](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/frontend/src/api/client.js)) using `VITE_API_URL`, Axios Bearer JWT attachment, automatic `401` logout/redirect, and role-guarded routes ([ProtectedRoute.jsx](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/frontend/src/components/ProtectedRoute.jsx)).
- **Backend:** Python Flask REST API ([app.py](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/backend/app.py)) with modular blueprints ([auth.py](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/backend/auth.py), [doctor.py](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/backend/doctor.py), [admin.py](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/backend/admin.py), [feedback.py](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/backend/feedback.py)), pooled MySQL connections ([database.py](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/backend/database.py)), centralized input validation ([validation.py](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/backend/validation.py)), and `Flask-Limiter` rate limiting.
- **Machine Learning Pipelines:** Trained and evaluated via [train.py](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ml_model/train.py) using `ColumnTransformer` (median/mode imputation, `StandardScaler` on continuous features, `OneHotEncoder` on multi-class categoricals) + Platt-calibrated `CalibratedClassifierCV` pipelines saved in [ml_model/artifacts/](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ml_model/artifacts/evaluation_metrics.json).
- **Database:** MySQL (`heart_disease_db`) defined in [database.sql](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/database/database.sql), including `doctor_patient_assignments` to enforce scoped clinical access.

---

## Project Structure

```text
HeartDiseasePredictionSystem/
├── .github/workflows/ci.yml         # GitHub Actions CI (lint, build, audit, MySQL + pytest)
├── .env.example                     # Environment configuration template
├── docker-compose.yml               # Multi-container MySQL + Flask + Nginx setup
├── requirements.txt                 # Pinned Python dependencies
├── database/
│   └── database.sql                 # MySQL DDL schema + seeded admin, demo doctor, patient & assignment
├── backend/
│   ├── Dockerfile
│   ├── pytest.ini
│   ├── app.py                       # Flask app factory, /predict, /history, /api/model-metrics, /health
│   ├── auth.py                      # Patient-only /register & rate-limited /login
│   ├── admin.py                     # Admin-only user directory, admin creation, & doctor-patient assignments
│   ├── doctor.py                    # Admin-provisioned doctor registration, scoped patient/report/note APIs
│   ├── feedback.py                  # Patient feedback submission & scoped retrieval
│   ├── config.py                    # Strict env loader (fails fast when secrets are absent)
│   ├── database.py                  # MySQLConnectionPool + context-managed cursor helpers
│   ├── limiter.py                   # Flask-Limiter configuration
│   ├── security.py                  # PyJWT HS256 token issue/verify, RBAC decorators, assignment checks
│   ├── validation.py                # Centralized strict validation for all 13 features & API payloads
│   ├── seed.py                      # Idempotent CLI database migration & demo seed helper
│   └── tests/                       # Isolated pytest test suite (security, validation, ML, workflows)
├── frontend/
│   ├── Dockerfile & nginx.conf
│   ├── .env.example
│   ├── package.json
│   └── src/
│       ├── api/client.js            # Shared Axios instance (VITE_API_URL + Bearer + 401 redirect)
│       ├── components/              # Navbar & ProtectedRoute
│       └── pages/                   # Patient, Doctor, and Admin portals
└── ml_model/
    ├── dataset/heart.csv            # UCI/Kaggle Heart Disease dataset (303 raw -> 302 cleaned rows)
    ├── train.py                     # Cleaning, nested 10-fold CV, calibration, charts & artifact export
    ├── test_model.py                # CLI pipeline inference smoke check
    ├── artifacts/                   # knn_pipeline.joblib, svm_pipeline.joblib, evaluation_metrics.json
    └── reports/                     # Generated CV, ROC, confusion matrix, and calibration charts
```

---

## Security & Access Control

1. **No Hard-Coded Secrets:** `AUTH_SECRET_KEY` and MySQL credentials (`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`) are loaded strictly from environment variables ([config.py](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/backend/config.py)). The backend refuses to start if required secrets are missing.
2. **PyJWT Authentication (`HS256`):** Tokens include `sub: "<role>:<id>"`, `user_id`, `role`, `iat`, and `exp` to eliminate cross-table ID confusion between `users` and `doctors`.
3. **Strict Role-Based Access Control (RBAC):**
   - `POST /register` is strictly locked to `patient` accounts (explicit `admin`/`doctor` role requests return `403`).
   - `POST /api/admin/register` requires `@require_role("admin")`.
   - `POST /api/doctor/register` requires `@require_role("admin")` (doctors cannot self-register).
   - **Scoped Clinical Care:** Doctors can only inspect patients, predictions, clinical notes, and reports for patients explicitly assigned to them via `doctor_patient_assignments`.
   - **Anti-Impersonation:** `POST /api/doctor/notes` derives `doctor_id` solely from the authenticated doctor's JWT; `POST /predict` and `POST /feedback` derive `user_id` from the authenticated user's JWT and reject mismatched IDs with `403`.
4. **Hardening:** Password minimum length of 8 characters (`Werkzeug` scrypt hashing), parameterized SQL queries across all routes, `Flask-Limiter` (`10 per minute`) on `/login` and `/api/doctor/login`, restricted `CORS_ORIGINS`, `FLASK_DEBUG=false` by default, and frontend `401` auto-redirect.

---

## Dataset Coding & ML Evaluation Summary

### Dataset (`ml_model/dataset/heart.csv`)
- **Cleaning:** 303 raw rows → 1 exact duplicate removed (**302 rows**). Missing-value encodings `ca = 4` (4 rows) and `thal = 0` (2 rows) are converted to `NaN` and imputed strictly inside training folds.
- **Target Label Coding:** `0 = Heart Disease` (138 rows), `1 = No Heart Disease` (164 rows).
- **Verified Feature Encodings:**
  - `sex`: `0` = Female, `1` = Male
  - `cp`: `0` = Typical Angina, `1` = Atypical Angina, `2` = Non-anginal Pain, `3` = Asymptomatic
  - `fbs`: `1` = Fasting Blood Sugar > 120 mg/dl, `0` = False
  - `restecg`: `0` = Normal, `1` = ST-T Wave Abnormality, `2` = Left Ventricular Hypertrophy
  - `exang`: `1` = Exercise Induced Angina Yes, `0` = No
  - `slope`: `0` = Downsloping, `1` = Flat, `2` = Upsloping
  - `ca`: `0–3` major vessels colored by fluoroscopy (`4` treated as missing and rejected by API)
  - `thal`: `1` = Fixed Defect, `2` = Normal, `3` = Reversible Defect (`0` treated as missing and rejected by API)

### Stratified 10-Fold Nested Cross-Validation Results (`n = 302`, Mean ± SD)

| Model | Accuracy | Recall (Disease) | Specificity | F1-Score | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| **KNN (Calibrated)** | `0.8309 ± 0.0539` | `0.7758 ± 0.1180` | `0.8787 ± 0.0816` | `0.8048 ± 0.0673` | `0.9172 ± 0.0550` |
| **SVM (Calibrated)** | `0.8440 ± 0.0595` | `0.7835 ± 0.1247` | `0.8967 ± 0.0710` | `0.8181 ± 0.0761` | `0.9068 ± 0.0688` |
| **Logistic Regression (Baseline)** | `0.8571 ± 0.0653` | `0.7907 ± 0.1176` | `0.9147 ± 0.0589` | `0.8322 ± 0.0827` | `0.9109 ± 0.0638` |
| **Dual Consensus (`KNN OR SVM`)** | `0.8309 ± 0.0661` | `0.8049 ± 0.1159` | `0.8540 ± 0.1014` | `0.8119 ± 0.0752` | `0.9171 ± 0.0611` |

Full details and confusion matrices are documented in [ML_EVALUATION_REPORT.md](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ML_EVALUATION_REPORT.md).

---

## Setup & Running Locally

### 1. Environment Configuration
```bash
cp .env.example .env
# Edit .env with your MySQL DB_PASSWORD and a strong random AUTH_SECRET_KEY
```

### 2. Database Initialization
Start MySQL 8.0+ and load [database.sql](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/database/database.sql):
```bash
mysql -u root -p < database/database.sql
```

### 3. Backend Setup & ML Training
```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux/macOS:
# source venv/bin/activate

pip install -r requirements.txt

# Optional: re-run nested 10-fold CV training & chart generation
python ml_model/train.py

# Migrate & verify demo seed accounts
cd backend
python seed.py
python app.py
```
Backend runs at `http://127.0.0.1:5000`.

### 4. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173`.

### 5. Running Automated Tests & Quality Checks
```bash
# Backend pytest suite (creates & cleans up isolated heart_disease_test_db)
cd backend
pytest

# Frontend lint, build & audit
cd ../frontend
npm run lint
npm run build
npm audit
```

---

## Demo Credentials (Seeded by `database/database.sql` & `backend/seed.py`)

| Role | Identifier | Password | Portal |
|---|---|---|---|
| **Patient** | `samir@gmail.com` | `Patient@123` | `/dashboard` |
| **Doctor** | `DOC-2026-01` or `dr.samir@cardio.org` | `doctorPassword123` | `/doctor/dashboard` |
| **Clinic Admin** | `admin@cardio.org` | `adminPassword123` | `/admin/dashboard` |

---

## Docker Compose (Deployment Configuration)

```bash
cp .env.example .env
# Set strong DB_PASSWORD and AUTH_SECRET_KEY in .env
docker compose up --build
```
