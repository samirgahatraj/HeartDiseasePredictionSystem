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

    try:
        port = int(port_raw)
    except ValueError as exc:
        raise RuntimeError(f"Invalid DB_PORT value: {port_raw}") from exc

    try:
        pool_size = max(1, min(32, int(pool_size_raw)))
    except ValueError as exc:
        raise RuntimeError(f"Invalid DB_POOL_SIZE value: {pool_size_raw}") from exc

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "database": database,
        "pool_size": pool_size,
    }


def get_cors_origins() -> list[str]:
    """Return allowed CORS origins from environment."""
    raw = os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    origins = [o.strip() for o in raw.split(",") if o.strip()]
    return origins or ["http://localhost:5173"]
