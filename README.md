# Heart Disease Prediction System (CardioScan AI)

A full-stack, machine learning-driven clinical screening support application for cardiovascular risk assessment (MCA Major Project). The system combines **calibrated K-Nearest Neighbors (KNN)** and **Support Vector Machine (SVM)** scikit-learn pipelines inside a **Role-Based Access Control (RBAC)** web platform supporting **Patients**, **Assigned Physicians**, and **Clinic Administrators**.

> **Medical Disclaimer:** This application is a **clinical screening aid only and does not constitute a medical diagnosis**. All results should be reviewed by a qualified healthcare professional.

---

## Key Architecture & Features

- **Frontend:** React 19 + Vite ([client.js](frontend/src/api/client.js)) supporting both explicit `VITE_API_URL` (e.g., `http://127.0.0.1:5000` in Vite dev) and same-origin reverse proxying (`VITE_API_URL=""` via [nginx.conf](frontend/nginx.conf) in Docker Compose), Axios Bearer JWT attachment, automatic `401` logout/redirect, and role-guarded routes ([ProtectedRoute.jsx](frontend/src/components/ProtectedRoute.jsx)).
- **Backend:** Python Flask REST API ([app.py](backend/app.py)) with modular blueprints ([auth.py](backend/auth.py), [doctor.py](backend/doctor.py), [admin.py](backend/admin.py), [feedback.py](backend/feedback.py)), pooled MySQL connections with optional SSL/TLS ([database.py](backend/database.py)), centralized input validation ([validation.py](backend/validation.py)), `ProxyFix` + security headers, and `Flask-Limiter` rate limiting.
- **Machine Learning Pipelines:** Trained and evaluated via [train.py](ml_model/train.py) using `ColumnTransformer` (median/mode imputation, `StandardScaler` on continuous features, `OneHotEncoder` on multi-class categoricals) + Platt-calibrated `CalibratedClassifierCV` pipelines saved in [ml_model/artifacts/](ml_model/artifacts/evaluation_metrics.json).
- **Database:** Pure production DDL schema in [database.sql](database/database.sql) (no demo accounts or default credentials), including `doctor_patient_assignments` to enforce scoped clinical access.

---

## Project Structure

```text
HeartDiseasePredictionSystem/
├── .github/workflows/ci.yml         # GitHub Actions CI (v7 actions: lint, build, audit, pytest, docker-compose)
├── .env.example                     # Environment configuration template
├── docker-compose.yml               # Final local deployment stack (MySQL + Flask + Nginx; private DB/API ports)
├── DEPLOY.md                        # Examiner Docker Compose guide & future cloud hosting notes
├── render.yaml                      # Optional future cloud deployment blueprint (not deployed)
├── requirements.txt                 # Pinned Python dependencies
├── database/
│   └── database.sql                 # Pure MySQL DDL schema (no demo accounts)
├── docs/
│   └── screenshots/                 # Verified E2E screenshots for Patient, Doctor, and Admin workflows
├── backend/
│   ├── Dockerfile
│   ├── pytest.ini
│   ├── app.py                       # Flask app factory, /api/predict, /api/history, /api/model-metrics, /api/health
│   ├── auth.py                      # Patient-only /api/register & rate-limited /api/login
│   ├── admin.py                     # Admin-only user directory, admin creation, & doctor-patient assignments
│   ├── doctor.py                    # Admin-provisioned doctor registration, scoped patient/report/note APIs
│   ├── feedback.py                  # Patient feedback submission & scoped retrieval
│   ├── config.py                    # Strict env loader (fails fast when secrets/CORS are absent in production)
│   ├── database.py                  # MySQLConnectionPool + SSL support + context-managed cursor helpers
│   ├── limiter.py                   # Flask-Limiter configuration
│   ├── security.py                  # PyJWT HS256 token issue/verify, RBAC decorators, assignment checks
│   ├── validation.py                # Centralized strict validation for all 13 features & API payloads
│   ├── seed.py                      # CLI database bootstrap (--demo opt-in disabled in production)
│   └── tests/                       # Isolated pytest test suite (28 tests)
├── frontend/
│   ├── Dockerfile & nginx.conf      # Multi-stage Vite + Nginx reverse-proxy container (/api/* -> backend:5000)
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
   - `POST /api/register` (and `/register`) is strictly locked to `patient` accounts (`403` on non-patient role requests).
   - `POST /api/admin/register` and `POST /api/doctor/register` require `@require_role("admin")`.
   - Doctors can only inspect patients, predictions, clinical notes, and reports for patients explicitly assigned via `doctor_patient_assignments`.
   - `POST /api/doctor/notes` derives `doctor_id` solely from the authenticated doctor's JWT; `POST /api/predict` and `POST /api/feedback` derive `user_id` from the authenticated user's JWT.
4. **Hardening:** 8-character password minimum (`Werkzeug` scrypt hashing), parameterized SQL queries, `Flask-Limiter` (`10 per minute`) on logins, strict `CORS_ORIGINS` (forbids `*`), `ProxyFix` + `FORCE_HTTPS` + security headers (`X-Content-Type-Options`, `X-Frame-Options`, HSTS), private MySQL/Flask container ports in Docker Compose, and frontend `401` auto-redirect.

---

## Prediction Rule, Calibrated Probabilities & ML Evaluation

- **Individual Calibrated Probabilities:** `POST /api/predict` returns calibrated `knn_probability` and `svm_probability` (`CalibratedClassifierCV`, Platt scaling) without any fabricated or combined outcome confidence percentages.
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

## Examiner Installation & Execution Instructions

### Option 1: Local Docker Compose Deployment (Primary Academic Demonstration Method)

1. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Update `.env` with strong values for `DB_PASSWORD`, `AUTH_SECRET_KEY`, `SEED_ADMIN_EMAIL`, and `SEED_ADMIN_PASSWORD`, and set `APP_ENV=production`, `CORS_ORIGINS=http://localhost:5173`, `VITE_API_URL=`, `SEED_DEMO_ACCOUNTS=false`, and `VITE_ENABLE_DEMO_AUTOFILL=false`.
2. **Start the containers:**
   ```bash
   docker compose up -d --build
   ```
3. **Access & examine all 3 workflows at `http://localhost:5173/`:**
   - **Clinic Admin:** Sign in at `/` (Admin tab) with your `.env` `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD` → provision a Doctor and assign patients.
   - **Patient:** Register a new patient at `/register`, sign in, evaluate risk at `/prediction`, view `/history`, and submit `/feedback`.
   - **Doctor:** Sign in at `/doctor/login` with the admin-provisioned account → view assigned patient timelines, record clinical notes, and print diagnostic reports.
4. **Tear down when finished:**
   ```bash
   docker compose down -v
   ```

See [DEPLOY.md](DEPLOY.md) for detailed configuration notes.

### Option 2: Running Directly in Local Dev Environment (Without Docker)

1. Start MySQL 8.0+ and load the schema:
   ```bash
   mysql -u root -p < database/database.sql
   ```
2. Configure `.env` (from `.env.example`) with `APP_ENV=development`, `DB_HOST=localhost`, `DB_PASSWORD`, `AUTH_SECRET_KEY`, `SEED_ADMIN_EMAIL`, and `SEED_ADMIN_PASSWORD`.
3. Install Python dependencies, bootstrap admin (or optional `--demo` accounts in non-production), and start Flask:
   ```bash
   python -m venv venv
   # Windows PowerShell: .\venv\Scripts\Activate.ps1
   # Linux/macOS: source venv/bin/activate
   pip install -r requirements.txt
   cd backend
   python seed.py          # admin only
   # python seed.py --demo # optional local academic demo accounts (blocked in production)
   python app.py
   ```
4. Start the React frontend:
   ```bash
   cd frontend
   npm ci
   npm run dev
   ```
   Open `http://localhost:5173/` (API runs at `http://127.0.0.1:5000`).

### Automated Tests & Quality Checks

```bash
# Backend pytest suite (creates & cleans up isolated heart_disease_test_db)
cd backend
pytest

# Frontend lint, build & audit
cd ../frontend
npm run lint
npm run build
npm audit --audit-level=high
```

---

## Deployment Status & Future Enhancement

- **Current Deployment:** Verified local deployment via **Docker Compose** (automated fresh-install + 3-role E2E verification passing in [GitHub Actions Run #50735344510](https://github.com/samirgahatraj/HeartDiseasePredictionSystem/actions/runs/50735344510)) and verified local React + Flask + MySQL + ML execution (documented in [TEST_RESULTS.md](TEST_RESULTS.md)).
- **Future Enhancement (External Cloud Hosting):** The system is intentionally **not** deployed to an external cloud host for this academic submission. External cloud hosting (such as Render + managed TLS MySQL via [`render.yaml`](render.yaml) or a HTTPS-terminated VPS) is documented in [DEPLOY.md](DEPLOY.md) as a future enhancement if required.
