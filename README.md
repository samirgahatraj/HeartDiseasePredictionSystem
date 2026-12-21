# Heart Disease Prediction System (CardioScan AI)

A full-stack, machine learning-driven clinical screening support application for cardiovascular risk assessment (MCA Major Project). The system combines **calibrated K-Nearest Neighbors (KNN)** and **Support Vector Machine (SVM)** scikit-learn pipelines inside a **Role-Based Access Control (RBAC)** web platform supporting **Patients**, **Assigned Physicians**, and **Clinic Administrators**.

> **Medical Disclaimer:** This application is a **clinical screening aid only and does not constitute a medical diagnosis**. All results should be reviewed by a qualified healthcare professional.

---

## Key Architecture & Features

- **Frontend:** React 19 + Vite ([client.js](frontend/src/api/client.js)) supporting both explicit `VITE_API_URL` (e.g., `http://127.0.0.1:5000` or `https://api.yourdomain.com`) and same-origin reverse proxying (`VITE_API_URL=""` via [nginx.conf](frontend/nginx.conf)), Axios Bearer JWT attachment, automatic `401` logout/redirect, and role-guarded routes ([ProtectedRoute.jsx](frontend/src/components/ProtectedRoute.jsx)).
- **Backend:** Python Flask REST API ([app.py](backend/app.py)) with modular blueprints ([auth.py](backend/auth.py), [doctor.py](backend/doctor.py), [admin.py](backend/admin.py), [feedback.py](backend/feedback.py)), pooled MySQL connections with optional SSL/TLS ([database.py](backend/database.py)), centralized input validation ([validation.py](backend/validation.py)), `ProxyFix` + HTTPS/security headers, and `Flask-Limiter` rate limiting.
- **Machine Learning Pipelines:** Trained and evaluated via [train.py](ml_model/train.py) using `ColumnTransformer` (median/mode imputation, `StandardScaler` on continuous features, `OneHotEncoder` on multi-class categoricals) + Platt-calibrated `CalibratedClassifierCV` pipelines saved in [ml_model/artifacts/](ml_model/artifacts/evaluation_metrics.json).
- **Database:** Pure production DDL schema in [database.sql](database/database.sql) (no demo accounts or default credentials), including `doctor_patient_assignments` to enforce scoped clinical access.

---

## Project Structure

```text
HeartDiseasePredictionSystem/
├── .github/workflows/ci.yml         # GitHub Actions CI (v7 actions: lint, build, audit, pytest, docker-compose)
├── .env.example                     # Environment configuration template
├── docker-compose.yml               # Multi-container MySQL + Flask + Nginx production setup
├── requirements.txt                 # Pinned Python dependencies
├── database/
│   └── database.sql                 # Pure MySQL DDL schema (no demo accounts)
├── docs/
│   └── screenshots/                 # Verified E2E screenshots for Patient, Doctor, and Admin workflows
├── backend/
│   ├── Dockerfile
│   ├── pytest.ini
│   ├── app.py                       # Flask app factory, /predict, /history, /api/model-metrics, /health
│   ├── auth.py                      # Patient-only /register & rate-limited /login
│   ├── admin.py                     # Admin-only user directory, admin creation, & doctor-patient assignments
│   ├── doctor.py                    # Admin-provisioned doctor registration, scoped patient/report/note APIs
│   ├── feedback.py                  # Patient feedback submission & scoped retrieval
│   ├── config.py                    # Strict env loader (fails fast when secrets/CORS are absent in production)
│   ├── database.py                  # MySQLConnectionPool + SSL support + context-managed cursor helpers
│   ├── limiter.py                   # Flask-Limiter configuration
│   ├── security.py                  # PyJWT HS256 token issue/verify, RBAC decorators, assignment checks
│   ├── validation.py                # Centralized strict validation for all 13 features & API payloads
│   ├── seed.py                      # CLI database bootstrap (--demo opt-in disabled in production)
│   └── tests/                       # Isolated pytest test suite (27 tests)
├── frontend/
│   ├── Dockerfile & nginx.conf      # Multi-stage Vite + Nginx reverse-proxy container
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

1. **No Hard-Coded Secrets or Production Demo Accounts:**
   - `AUTH_SECRET_KEY` and MySQL credentials (`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`) are loaded strictly from environment variables ([config.py](backend/config.py)).
   - [database.sql](database/database.sql) contains schema DDL only. Initial administrator credentials are configured via `SEED_ADMIN_EMAIL` and `SEED_ADMIN_PASSWORD` environment variables.
   - Demo accounts are **disabled by default** and blocked when `APP_ENV=production` ([seed.py](backend/seed.py)); UI autofill hints are disabled unless `VITE_ENABLE_DEMO_AUTOFILL=true`.
2. **PyJWT Authentication (`HS256`):** Tokens include `sub: "<role>:<id>"`, `user_id`, `role`, `iat`, and `exp` to eliminate cross-table ID confusion between `users` and `doctors`.
3. **Strict Role-Based Access Control (RBAC):**
   - `POST /register` is strictly locked to `patient` accounts (`403` on non-patient role requests).
   - `POST /api/admin/register` and `POST /api/doctor/register` require `@require_role("admin")`.
   - Doctors can only inspect patients, predictions, clinical notes, and reports for patients explicitly assigned via `doctor_patient_assignments`.
   - `POST /api/doctor/notes` derives `doctor_id` solely from the authenticated doctor's JWT; `POST /predict` and `POST /feedback` derive `user_id` from the authenticated user's JWT.
4. **Hardening:** 8-character password minimum (`Werkzeug` scrypt hashing), parameterized SQL queries, `Flask-Limiter` (`10 per minute`) on logins, strict `CORS_ORIGINS` (forbids `*`), `ProxyFix` + `FORCE_HTTPS` + security headers (`X-Content-Type-Options`, `X-Frame-Options`, HSTS), and frontend `401` auto-redirect.

---

## Prediction Rule, Calibrated Probabilities & ML Evaluation

- **Individual Calibrated Probabilities:** `POST /predict` returns calibrated `knn_probability` and `svm_probability` (`CalibratedClassifierCV`, Platt scaling) without any fabricated or combined outcome confidence percentages.
- **OR-Based Classification Rule:** `High Risk` is flagged if **either** the calibrated KNN model **or** the calibrated SVM model predicts Heart Disease (`P(Disease) >= 0.50`); `Low Risk` requires **both** models to predict No Heart Disease.
- **Legacy Historical Records:** Pre-calibration database rows lacking `knn_probability` / `svm_probability` are flagged `is_legacy_record: true` and rendered as `Legacy (pre-calibration)` without surfacing legacy fabricated percentages.

### Stratified 10-Fold Nested Cross-Validation Results (`n = 302`, Mean ± SD)

| Model | Accuracy | Recall (Disease) | Specificity | F1-Score | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| **KNN (Calibrated)** | `0.8309 ± 0.0539` | `0.7758 ± 0.1180` | `0.8787 ± 0.0816` | `0.8048 ± 0.0673` | `0.9172 ± 0.0550` |
| **SVM (Calibrated)** | `0.8440 ± 0.0595` | `0.7835 ± 0.1247` | `0.8967 ± 0.0710` | `0.8181 ± 0.0761` | `0.9068 ± 0.0688` |
| **Logistic Regression (Baseline)** | `0.8571 ± 0.0653` | `0.7907 ± 0.1176` | `0.9147 ± 0.0589` | `0.8322 ± 0.0827` | `0.9109 ± 0.0638` |
| **Dual Consensus (`KNN OR SVM`)** | `0.8309 ± 0.0661` | `0.8049 ± 0.1159` | `0.8540 ± 0.1014` | `0.8119 ± 0.0752` | `0.9171 ± 0.0611` |

Full details, dataset feature encodings, and comparison charts are documented in [ML_EVALUATION_REPORT.md](ML_EVALUATION_REPORT.md).

---

## Setup & Running Locally

### 1. Environment Configuration
```bash
cp .env.example .env
# Edit .env with DB_PASSWORD, AUTH_SECRET_KEY, SEED_ADMIN_EMAIL, and SEED_ADMIN_PASSWORD
```

### 2. Database Initialization
Start MySQL 8.0+ and load the schema:
```bash
mysql -u root -p < database/database.sql
```

### 3. Backend Setup & Seeding
```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux/macOS:
# source venv/bin/activate

pip install -r requirements.txt

cd backend
# Production/clean initialization (creates environment-configured admin only, no demo accounts):
python seed.py

# Optional local development/academic demo seeding (disabled when APP_ENV=production):
python seed.py --demo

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

### 5. Automated Tests & Quality Checks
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

## Docker Compose (Production-Ready Container Stack)

```bash
cp .env.example .env
# Set APP_ENV=production, strong DB_PASSWORD, AUTH_SECRET_KEY,
# SEED_ADMIN_EMAIL, SEED_ADMIN_PASSWORD, and CORS_ORIGINS in .env
docker compose up --build -d
```

- **Deployment Status:** Not yet deployed to an external cloud host (awaiting deployment target selection and authorization). See [TEST_RESULTS.md](TEST_RESULTS.md) and [INSTRUCTOR_REVIEW_RESOLUTION.md](INSTRUCTOR_REVIEW_RESOLUTION.md) for verified test and CI details.
