# Heart Disease Prediction System (CardioScan AI)

A full-stack, machine learning-driven clinical decision support system for cardiovascular risk assessment. Developed for academic and clinical research purposes (MCA Major Project), the platform features dual-model classification (**K-Nearest Neighbors** + **Support Vector Machine**) and **Role-Based Access Control (RBAC)** supporting Patients and Attending Physicians/Clinics.

---

## 🌟 Key Highlights & System Architecture

- **Frontend**: React.js (Vite) + Modern Responsive Vanilla & Clinical CSS.
- **Backend**: Python Flask REST API with modular Blueprint architecture (`backend/doctor.py`, `backend/auth.py`, `backend/feedback.py`, `backend/app.py`).
- **Machine Learning Engine**:
  - **KNN (K-Nearest Neighbors, k=5)**: Evaluates local non-linear biomarker feature proximity.
  - **SVM (Support Vector Classifier, Linear Kernel)**: Maximum-margin hyper-plane separation.
  - **Clinical Consensus Logic**: Evaluates 13 cardiovascular biomarkers; prioritizes clinical safety by flagging high risk if either model detects disease markers.
- **Database**: MySQL (`heart_disease_db`) with relational integrity and foreign keys.
- **Role-Based Access Control (RBAC)**:
  - **Patient Portal**: Self-service diagnostics, longitudinal prediction history, and feedback.
  - **Doctor / Clinic Portal**: Dedicated physician sign-in, patient directory, clinical notes, dual-model comparison matrix, and printable clinical reports.
  - **Clinic Admin Portal**: System security console and user directory.

---

## 🏗️ Project Structure

```
HeartDiseasePredictionSystem/
│
├── backend/
│   ├── app.py                 # Flask server & ML prediction pipeline (KNN + SVM)
│   ├── auth.py                # Authentication endpoints & role verification
│   ├── admin.py               # Clinic Admin endpoints
│   ├── database.py            # MySQL database connection
│   ├── doctor.py              # Doctor Blueprint: registration, login, stats, notes, reports
│   ├── feedback.py            # Patient feedback endpoints
│   ├── security.py            # HMAC-SHA256 bearer tokens, RBAC decorators, validation
│   ├── test_security.py       # Automated security test suite
│   ├── knn_model.pkl          # Trained KNN model
│   ├── svm_model.pkl          # Trained SVM model
│   └── scaler.pkl             # StandardScaler for 13 biomarkers
│
├── database/
│   └── database.sql           # Complete MySQL database DDL schema
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.jsx         # Role-aware navigation header (Patient / Doctor / Admin)
│   │   │   ├── Navbar.css
│   │   │   └── ProtectedRoute.jsx # Client-side route guards (RBAC)
│   │   ├── pages/
│   │   │   ├── Login.jsx          # Role-switchable login (Patient, Doctor, Admin)
│   │   │   ├── Register.jsx       # Patient registration
│   │   │   ├── Dashboard.jsx      # Patient personal health dashboard
│   │   │   ├── Prediction.jsx     # 13-parameter clinical entry form with dual-model output
│   │   │   ├── History.jsx        # Patient assessment history
│   │   │   ├── Feedback.jsx       # User experience feedback with star ratings
│   │   │   ├── DoctorLogin.jsx    # Dedicated doctor sign-in
│   │   │   ├── DoctorRegister.jsx # Doctor & clinic registration
│   │   │   ├── DoctorDashboard.jsx# Physician KPIs, analytics & monitoring
│   │   │   ├── PatientList.jsx    # Doctor patient management directory
│   │   │   ├── PatientDetails.jsx # Clinical chart, history & doctor notes
│   │   │   ├── DoctorReports.jsx  # Printable PDF clinical diagnostic report
│   │   │   └── AdminDashboard.jsx # Clinic administrator console
│   │   ├── App.jsx                # React Router route registry with ProtectedRoute
│   │   └── main.jsx               # Axios Bearer token interceptor
│   └── package.json
│
├── ml_model/
│   ├── check_dataset.py       # Dataset inspection script
│   ├── train_models.py        # Model training & serialization script
│   ├── knn_model.pkl
│   ├── svm_model.pkl
│   └── scaler.pkl
│
└── README.md
```

---

## 🗄️ Database Schema & Changes

The system connects to MySQL `heart_disease_db`. Complete definitions are stored in [`database/database.sql`](file:///database/database.sql).

### 1. `users` Table
Stores patient and system user accounts.
- `id` (INT, PK, AUTO_INCREMENT)
- `name` (VARCHAR(100))
- `email` (VARCHAR(100), UNIQUE)
- `password` (VARCHAR(255) - hashed)
- `role` (VARCHAR(20) DEFAULT 'patient')
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP)

### 2. `doctors` Table
Stores accredited clinic and physician profiles.
- `id` (INT, PK, AUTO_INCREMENT)
- `doctor_id` (VARCHAR(50), UNIQUE) — e.g. `DOC-2026-01`
- `name` (VARCHAR(100))
- `email` (VARCHAR(100), UNIQUE)
- `password` (VARCHAR(255) - Werkzeug hashed)
- `specialization` (VARCHAR(100)) — e.g. "Cardiologist"
- `clinic_hospital` (VARCHAR(150))
- `phone` (VARCHAR(20))
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP)

### 3. `predictions` Table
Stores cardiovascular assessment inputs and dual-model classification results.
- `id` (INT, PK, AUTO_INCREMENT)
- `user_id` (INT, FK -> `users.id`)
- `age`, `sex`, `cp`, `trestbps`, `chol`, `fbs`, `restecg`, `thalach`, `exang`, `oldpeak`, `slope`, `ca`, `thal`
- `knn_prediction` (VARCHAR(50)) — *K-Nearest Neighbors result*
- `svm_prediction` (VARCHAR(50)) — *Support Vector Machine result*
- `prediction` (VARCHAR(100)) — *Final consensus diagnostic outcome*
- `confidence` (VARCHAR(20) DEFAULT '90%')
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP)

### 4. `doctor_notes` Table
Stores physician consultation feedback, recommendations, and lifestyle prescriptions.
- `id` (INT, PK, AUTO_INCREMENT)
- `doctor_id` (INT, FK -> `doctors.id`)
- `patient_id` (INT, FK -> `users.id`)
- `notes` (TEXT)
- `date` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP)

### 5. `feedback` Table
Stores user reviews and ratings.
- `id` (INT, PK, AUTO_INCREMENT)
- `user_id` (INT, FK -> `users.id`)
- `message` (TEXT)
- `rating` (INT)
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP)

---

## 📡 REST API Reference

### Patient Authentication & Core Services
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/register` | Register new patient account |
| `POST` | `/login` | Authenticate patient; returns `{token, user_id, name, role}` |
| `POST` | `/predict` | Dual ML evaluation (KNN + SVM) across 13 parameters |
| `GET` | `/history/<user_id>` | Retrieve historical predictions for a patient (authenticated) |
| `POST` | `/feedback` | Submit system feedback (authenticated) |

### Doctor & Clinic Module APIs (`/api/doctor/*`)
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/doctor/register` | Register new physician account with Doctor ID & clinic credentials |
| `POST` | `/api/doctor/login` | Authenticate doctor with Doctor ID/Email and password |
| `GET` | `/api/doctor/dashboard-stats` | Aggregated KPIs (total patients, predictions, high-risk count, recent feed) |
| `GET` | `/api/doctor/patients` | Search and list registered patients with total records and latest risk |
| `GET` | `/api/doctor/patients/<id>` | Patient clinical chart: demographics, prediction timeline, and doctor notes |
| `GET` | `/api/doctor/predictions` | Cross-validated prediction logs with risk and name search filters |
| `POST` | `/api/doctor/notes` | Create a clinical note/prescription for a patient |
| `GET` | `/api/doctor/notes/<patient_id>` | Fetch all historical notes for a specific patient |
| `GET` | `/api/doctor/reports/<id>` | Complete diagnostic report bundle for a specific prediction ID |

### Clinic Admin APIs (`/api/admin/*`)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/admin/users` | List all users and clinicians (admin-only) |
| `GET` | `/api/admin/stats` | System overview counts (admin-only) |

---

## 🩺 Prediction Logic & Clinical Metrics

The prediction engine evaluates 13 key cardiovascular biomarkers:
1. **Age**: Patient age in years
2. **Sex**: 1 = Male, 0 = Female
3. **Chest Pain Type (`cp`)**: 0 = Typical Angina, 1 = Atypical Angina, 2 = Non-anginal, 3 = Asymptomatic
4. **Resting Blood Pressure (`trestbps`)**: mm Hg on admission to the hospital
5. **Serum Cholesterol (`chol`)**: mg/dl
6. **Fasting Blood Sugar > 120 mg/dl (`fbs`)**: 1 = True, 0 = False
7. **Resting ECG (`restecg`)**: 0 = Normal, 1 = ST-T wave abnormality, 2 = Left ventricular hypertrophy
8. **Maximum Heart Rate Achieved (`thalach`)**: bpm
9. **Exercise Induced Angina (`exang`)**: 1 = Yes, 0 = No
10. **ST Depression (`oldpeak`)**: Induced by exercise relative to rest
11. **Slope of Peak Exercise ST (`slope`)**: 0 = Upsloping, 1 = Flat, 2 = Downsloping
12. **Major Vessels (`ca`)**: 0-3 colored by fluoroscopy
13. **Thalassemia (`thal`)**: 1 = Normal, 2 = Fixed Defect, 3 = Reversible Defect

## 🔬 Machine Learning Model Comparison

The system utilizes two supervised learning algorithms for automated cardiovascular risk stratification:
- **K-Nearest Neighbor (KNN)**: Evaluates local non-linear proximity (k=5 neighbors) across 13 clinical biomarkers (Accuracy: ~90.16%).
- **Support Vector Machine (SVM)**: Constructs a linear optimal separating hyperplane to differentiate healthy cardiac states from disease states (Accuracy: ~86.88%).

### Model Outputs & Clinical Consensus
The prediction result page displays both individual model outputs and the consolidated final assessment:
- **KNN Model Prediction**: `❤️ Heart Disease` or `💚 No Heart Disease`
- **SVM Model Prediction**: `❤️ Heart Disease` or `💚 No Heart Disease`
- **Final Assessment**: `HIGH RISK` or `LOW RISK`
- **Prediction Confidence**: e.g., `90%` calculated from nearest neighbor class probabilities and model agreement.

If either model detects elevated risk markers, the ensemble consensus prioritizes patient safety and alerts with a **High Risk** diagnosis for clinical review.

---

## 🔒 Security Features & Architecture

The application implements defense-in-depth security engineering designed to protect patient health information (PHI) and clinical records:

### 1. SQL Injection Prevention (Parameterized Queries)
- **Prepared Statements**: 100% of database interactions across Flask routes utilize parameterized queries with prepared statement bindings (`%s` placeholders).
- **No Query Concatenation**: User input is never concatenated directly into raw SQL strings.
- **Input Sanitization & Validation**:
  - Email addresses are strictly validated against RFC-compliant regex patterns and length boundaries.
  - Clinical values (biomarkers, IDs, ratings) undergo strict typecasting and range checking prior to query execution.
  - Malicious injection payloads such as `admin' OR '1'='1` are treated as literal input strings and rejected with safe `401 Unauthorized` responses.

### 2. Password Hashing Security (Werkzeug)
- **Zero Plaintext Storage**: All user, doctor, and administrator passwords are encrypted using Werkzeug's secure hashing algorithms (`generate_password_hash` with `scrypt`/`pbkdf2:sha256`).
- **Cryptographic Verification**: Sign-ins use `check_password_hash()` for constant-time cryptographic comparison, preventing timing attacks.
- **Password Strength Enforcement**: Mandatory minimum length constraints (at least 6 characters) enforced at registration.
- **Data Protection**: Password hashes are strictly omitted from `SELECT` projections and are never transmitted in API responses.

### 3. Role-Based Authentication & Access Control (RBAC)
- **Three Core System Roles**:
  1. **Patient**: Access to personal risk prediction (`/prediction`), longitudinal assessment history (`/history`), personal dashboard (`/dashboard`), and feedback.
  2. **Doctor**: Access to clinical console (`/doctor/dashboard`), patient registry (`/doctor/patients`), clinical timelines, and diagnostic reports (`/doctor/reports`).
  3. **Clinic Admin**: Access to security administration (`/admin/dashboard`) and user registry (`/api/admin/users`).
- **Stateless Bearer Tokens**:
  - Issues cryptographically signed HMAC-SHA256 Bearer tokens upon successful login.
  - Tokens contain user ID, role, email, and automated expiration timestamps (`exp`).
- **Backend Route Protection**:
  - Flask routes are protected via decorators (`@require_auth`, `@require_role('doctor')`, `@require_role('admin')`).
  - Unauthorized calls return `401 Unauthorized` (missing/invalid token) or `403 Forbidden` (insufficient role privileges).
  - Cross-patient data isolation: Patients cannot access records or history belonging to other user IDs.
- **Frontend Route Guards (`ProtectedRoute.jsx`)**:
  - React Router routes are wrapped with role-checking guards that inspect active session tokens.
  - Unauthorized URL entries automatically redirect users to their respective authorized dashboards.

### 4. Sanitized Error Handling & Information Leakage Prevention
- Database operational errors, SQL syntax exceptions, and internal tracebacks (`str(e)`) are logged strictly server-side.
- Client-facing APIs return standardized, user-friendly error messages (e.g., `"Invalid credentials"`, `"Unauthorized access"`, `"Something went wrong. Please try again later."`).

---

## 👥 Default Demo Credentials

### Patient Account
- **Email**: `samir@gmail.com`
- **Password**: `12345`
- **Role**: Patient (redirects to `/dashboard`)

### Doctor Account
- **Doctor ID**: `DOC-2026-01`
- **Email**: `dr.samir@cardio.org`
- **Password**: `doctorPassword123`
- **Role**: Doctor (redirects to `/doctor/dashboard`)

### Clinic Administrator Account
- **Email**: `admin@cardio.org`
- **Password**: `adminPassword123`
- **Role**: Clinic Admin (redirects to `/admin/dashboard`)

---

## 🧪 Security Verification & Automated Testing

An automated security test suite is located at `backend/test_security.py`. To run the verification tests:

```bash
cd backend
python test_security.py
```

The test script automatically verifies:
1. **SQL Injection**: Injection payloads like `admin' OR '1'='1` are rejected with `401`.
2. **Password Verification**: Validates hashing for Patient, Doctor, and Admin accounts.
3. **RBAC API Protection**: Confirms patients cannot access Doctor or Admin APIs (`403 Forbidden`).
4. **Data Isolation**: Verifies Patient 1 cannot read Patient 2's medical history (`403 Forbidden`).

---

## 🚀 Getting Started & Setup

### Prerequisites
- Python 3.9+
- Node.js 18+ and npm
- MySQL Server (XAMPP, WampServer, or native MySQL 8.0+)

### 1. Database Setup
1. Start your MySQL server.
2. Run the SQL initialization script:
   ```sql
   mysql -u root -p < database/database.sql
   ```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
python app.py
```
*Backend runs on `http://127.0.0.1:5000`.*

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
*Frontend runs on `http://localhost:5173`.*

---

## 👨‍💻 Authors & Academic Note
- **Author**: Samir Gahatraj
- Developed as an MCA Major Project. Designed strictly for educational and clinical research demonstration.
