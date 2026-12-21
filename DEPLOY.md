# External Deployment Guide

This project is pre-configured for external deployment with **no hard-coded secrets**, **TLS/HTTPS proxy awareness (`ProxyFix`)**, **strict CORS**, and **demo accounts disabled in production**.

---

## Option A: Render Blueprint (`render.yaml` + Managed MySQL)

1. Provision a MySQL 8.0 database (e.g., Aiven, Railway MySQL, PlanetScale/RDS) and initialize the schema using `database/database.sql` (schema DDL only).
2. Connect the GitHub repository to Render using [`render.yaml`](render.yaml):
   - **`cardioscan-backend` (Docker Web Service):**
     - `APP_ENV=production`
     - `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` (and `DB_SSL_CA` if using managed TLS MySQL)
     - `AUTH_SECRET_KEY` (auto-generated or 64-char hex secret)
     - `CORS_ORIGINS=https://<your-frontend-domain>`
     - `SEED_ADMIN_EMAIL` & `SEED_ADMIN_PASSWORD` (strong password, >= 8 chars)
     - `SEED_DEMO_ACCOUNTS=false`, `TRUST_PROXY=true`
   - **`cardioscan-frontend` (Static Site):**
     - `VITE_API_URL=https://<your-backend-domain>`
     - `VITE_ENABLE_DEMO_AUTOFILL=false`
     - SPA rewrite rule `/* -> /index.html` included in `render.yaml`.

---

## Option B: Single-Host VPS with Docker Compose & HTTPS Reverse Proxy

1. On the server (Ubuntu/Debian with Docker Engine & Compose v2):
   ```bash
   git clone https://github.com/samirgahatraj/HeartDiseasePredictionSystem.git
   cd HeartDiseasePredictionSystem
   cp .env.example .env
   ```
2. Set production values in `.env`:
   - `APP_ENV=production`
   - `DB_PASSWORD=<strong-db-password>`
   - `AUTH_SECRET_KEY=<64-char-hex-secret>`
   - `SEED_ADMIN_EMAIL=<your-admin-email>`
   - `SEED_ADMIN_PASSWORD=<strong-admin-password>`
   - `CORS_ORIGINS=https://<your-domain>`
   - `VITE_API_URL=` (empty string; Nginx proxies `/api/*` internally)
   - `VITE_ENABLE_DEMO_AUTOFILL=false`
   - `SEED_DEMO_ACCOUNTS=false`
3. Start the stack (`mysql` and `backend` stay private on the Docker network; only Nginx is exposed):
   ```bash
   docker compose up -d --build
   ```
4. Terminate TLS/HTTPS in front of Nginx (e.g., Caddy, Traefik, or host Nginx + Certbot) forwarding `https://<your-domain>` to `http://127.0.0.1:5173` with `X-Forwarded-Proto: https`.
