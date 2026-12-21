# Deployment & Examiner Execution Guide

**Deployment Model:** Local container deployment using **Docker Compose** (for academic demonstration and local evaluation).  
**External Cloud Hosting Status:** Not deployed externally. Cloud deployment is documented below strictly as a **Future Enhancement** unless explicitly required.

---

## 1. Examiner Quick-Start: Local Docker Compose Deployment (Recommended)

### Prerequisites
- Docker Engine & Docker Compose v2 (`docker compose version`)
- Git

### Step-by-Step Setup & Launch
1. **Clone the repository:**
   ```bash
   git clone https://github.com/samirgahatraj/HeartDiseasePredictionSystem.git
   cd HeartDiseasePredictionSystem
   ```
2. **Create `.env` from `.env.example`:**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and configure strong credentials (no default secrets exist in source control):
   ```dotenv
   APP_ENV=production
   DB_PASSWORD=StrongMySQLPassword123!
   DB_NAME=heart_disease_db
   AUTH_SECRET_KEY=<generate 64-char hex with: python -c "import secrets; print(secrets.token_hex(32))">
   CORS_ORIGINS=http://localhost:5173
   SEED_ADMIN_EMAIL=admin@clinic.org
   SEED_ADMIN_PASSWORD=StrongAdminPassword123!
   SEED_DEMO_ACCOUNTS=false
   VITE_API_URL=
   VITE_ENABLE_DEMO_AUTOFILL=false
   ```
3. **Build and start the full stack (MySQL + Flask ML Backend + Nginx/React Frontend):**
   ```bash
   docker compose up -d --build
   ```
   - `mysql` initializes cleanly from pure-DDL [`database/database.sql`](database/database.sql) (no demo accounts or default hashes).
   - `backend` (`Gunicorn` + Flask + calibrated KNN & SVM `.joblib` pipelines) boots, verifies schema, and provisions only the environment-configured administrator (`SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD`).
   - `frontend` (Nginx serving the built React SPA) reverse-proxies `/api/*` and `/health` internally to `backend:5000`.
   - MySQL (`3306`) and Flask (`5000`) remain private on the Docker Compose network; only Nginx (`http://localhost:5173`) is exposed to the host.
4. **Verify health & open the application:**
   - Check `http://localhost:5173/api/health` → returns `{"status":"ok"}`.
   - Open `http://localhost:5173/` in a browser:
     - **Administrator:** Sign in using `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD` → provision accredited doctors and manage doctor-patient assignments in `/admin/dashboard`.
     - **Patient:** Register at `/register` → sign in → run screening assessment at `/prediction` → review `/history` and `/feedback`.
     - **Doctor:** Sign in at `/doctor/login` (using admin-provisioned credentials) → inspect assigned patients, clinical notes, and printable reports.
5. **Stop and clean up:**
   ```bash
   docker compose down -v
   ```

---

## 2. Alternative Local Verification (Python `venv` + Vite + Local MySQL)

For environments without Docker Desktop installed locally:
1. Start local MySQL 8.0+ and run `mysql -u root -p < database/database.sql`.
2. Configure `.env` (see `.env.example`, setting `DB_HOST=localhost`, `APP_ENV=development`).
3. Backend:
   ```bash
   python -m venv venv
   # Activate venv, then:
   pip install -r requirements.txt
   cd backend
   python seed.py          # provisions env-configured admin only
   # Optional for local academic demo only (disabled when APP_ENV=production):
   # python seed.py --demo
   python app.py
   ```
4. Frontend:
   ```bash
   cd frontend
   npm ci
   npm run dev
   ```
   Open `http://localhost:5173/`.

---

## 3. Future Enhancement: External Cloud Hosting

External cloud deployment is **not active** and is reserved as a future enhancement. If cloud hosting is required later:
- A starter [`render.yaml`](render.yaml) blueprint is included for Render (`cardioscan-backend` Docker Web Service + `cardioscan-frontend` Static Site with SPA rewrite) paired with a TLS-enabled managed MySQL 8.0 database (`DB_SSL_CA`, `DB_SSL_VERIFY_IDENTITY=true`, `CORS_ORIGINS=https://<frontend-domain>`, `TRUST_PROXY=true`, `FORCE_HTTPS=true`).
- For single-host VPS deployment, place a TLS reverse proxy (Caddy, Traefik, or host Nginx + Let's Encrypt Certbot) in front of `docker compose up -d --build` forwarding HTTPS traffic with `X-Forwarded-Proto: https`.
