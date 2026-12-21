"""Application configuration loader.

Loads environment variables from `.env` (if present) and enforces required
secrets and database credentials without any hard-coded fallbacks.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent

# Load root .env first, then backend/.env if present (never override explicit env vars)
load_dotenv(BASE_DIR / ".env", override=False)
load_dotenv(BACKEND_DIR / ".env", override=False)


def get_app_env() -> str:
    """Return normalized application environment ('development', 'testing', 'production')."""
    return os.environ.get("APP_ENV", "development").strip().lower() or "development"


def is_production() -> bool:
    """Return True when running in production mode."""
    return get_app_env() == "production"


def is_demo_seeding_enabled() -> bool:
    """Demo accounts are disabled in production and opt-in otherwise."""
    if is_production():
        return False
    return os.environ.get("SEED_DEMO_ACCOUNTS", "false").strip().lower() == "true"


def get_required_env(name: str) -> str:
    """Return a non-empty environment variable or raise RuntimeError."""
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required environment variable '{name}'. "
            "Configure it in the environment or in .env (see .env.example)."
        )
    return value


def get_auth_secret() -> str:
    """Return the JWT signing secret from environment variables."""
    secret = get_required_env("AUTH_SECRET_KEY")
    if len(secret) < 16:
        raise RuntimeError(
            "AUTH_SECRET_KEY must be at least 16 characters long."
        )
    return secret


def get_db_config() -> dict:
    """Return MySQL connection parameters from environment variables."""
    host = get_required_env("DB_HOST")
    user = get_required_env("DB_USER")
    password = get_required_env("DB_PASSWORD")
    database = get_required_env("DB_NAME")
    port_raw = os.environ.get("DB_PORT", "3306").strip()
    pool_size_raw = os.environ.get("DB_POOL_SIZE", "5").strip()
    ssl_ca = os.environ.get("DB_SSL_CA", "").strip()
    ssl_verify = os.environ.get("DB_SSL_VERIFY_IDENTITY", "false").strip().lower() == "true"

    try:
        port = int(port_raw)
    except ValueError as exc:
        raise RuntimeError(f"Invalid DB_PORT value: {port_raw}") from exc

    try:
        pool_size = max(1, min(32, int(pool_size_raw)))
    except ValueError as exc:
        raise RuntimeError(f"Invalid DB_POOL_SIZE value: {pool_size_raw}") from exc

    cfg = {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "database": database,
        "pool_size": pool_size,
        "connection_timeout": 10,
    }
    if ssl_ca:
        cfg["ssl_ca"] = ssl_ca
        cfg["ssl_verify_identity"] = ssl_verify
    return cfg


def get_cors_origins() -> list[str]:
    """Return allowed CORS origins from environment (strict in production)."""
    raw = os.environ.get("CORS_ORIGINS", "").strip()
    if not raw:
        if is_production():
            raise RuntimeError(
                "CORS_ORIGINS must be explicitly set in production (e.g. https://app.example.com)."
            )
        raw = "http://localhost:5173,http://127.0.0.1:5173"

    origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    if any(o == "*" for o in origins):
        raise RuntimeError("Wildcard '*' is not allowed in CORS_ORIGINS.")
    if not origins:
        raise RuntimeError("CORS_ORIGINS must contain at least one valid origin.")
    return origins
