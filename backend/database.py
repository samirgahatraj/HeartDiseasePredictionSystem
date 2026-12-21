"""MySQL database connection pool and context-managed cursor helpers."""

from contextlib import contextmanager
import logging
import mysql.connector
from mysql.connector import pooling
from config import get_db_config

logger = logging.getLogger(__name__)

_pool: pooling.MySQLConnectionPool | None = None
_pool_signature: tuple | None = None


def reset_pool() -> None:
    """Reset the cached connection pool (useful when test config changes)."""
    global _pool, _pool_signature
    _pool = None
    _pool_signature = None


def _get_pool() -> pooling.MySQLConnectionPool:
    """Lazily create or refresh the MySQL connection pool from env config."""
    global _pool, _pool_signature
    cfg = get_db_config()
    sig = (
        cfg["host"],
        cfg["port"],
        cfg["user"],
        cfg["database"],
        cfg["pool_size"],
        cfg.get("ssl_ca", ""),
    )

    if _pool is None or _pool_signature != sig:
        pool_kwargs = {
            "pool_name": "cardio_pool",
            "pool_size": cfg["pool_size"],
            "pool_reset_session": True,
            "host": cfg["host"],
            "port": cfg["port"],
            "user": cfg["user"],
            "password": cfg["password"],
            "database": cfg["database"],
            "connection_timeout": cfg["connection_timeout"],
            "autocommit": False,
        }
        if "ssl_ca" in cfg:
            pool_kwargs["ssl_ca"] = cfg["ssl_ca"]
            pool_kwargs["ssl_verify_identity"] = cfg.get("ssl_verify_identity", False)

        _pool = pooling.MySQLConnectionPool(**pool_kwargs)
        _pool_signature = sig
    return _pool


def get_connection():
    """Obtain a healthy pooled MySQL connection with automatic reconnect ping."""
    try:
        conn = _get_pool().get_connection()
        if not conn.is_connected():
            conn.reconnect(attempts=3, delay=1)
        return conn
    except mysql.connector.Error as err:
        logger.error("Database connection error: %s", err.msg)
        raise


@contextmanager
def get_db_connection():
    """Context manager yielding a pooled MySQL connection that always closes."""
    conn = get_connection()
    try:
        yield conn
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        try:
            conn.close()
        except Exception:
            pass


@contextmanager
def get_db_cursor(dictionary: bool = False, commit: bool = False):
    """Context manager yielding a cursor and automatically managing commit/close."""
    with get_db_connection() as conn:
        cursor = conn.cursor(dictionary=dictionary)
        try:
            yield cursor
            if commit:
                conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            raise
        finally:
            try:
                cursor.close()
            except Exception:
                pass


def ensure_schema_migrations() -> None:
    """Ensure new schema tables/columns exist on existing databases."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS doctor_patient_assignments (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    doctor_id INT NOT NULL,
                    patient_id INT NOT NULL,
                    assigned_by INT NULL,
                    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY uq_doctor_patient (doctor_id, patient_id),
                    FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE,
                    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (assigned_by) REFERENCES users(id) ON DELETE SET NULL
                )
                """
            )

            cursor.execute("SHOW COLUMNS FROM predictions")
            existing_cols = {row[0] for row in cursor.fetchall()}
            alter_statements = []
            if "knn_probability" not in existing_cols:
                alter_statements.append("ADD COLUMN knn_probability FLOAT NULL")
            if "svm_probability" not in existing_cols:
                alter_statements.append("ADD COLUMN svm_probability FLOAT NULL")
            if "consensus_probability" not in existing_cols:
                alter_statements.append("ADD COLUMN consensus_probability FLOAT NULL")

            if alter_statements:
                cursor.execute(f"ALTER TABLE predictions {', '.join(alter_statements)}")

            conn.commit()
        finally:
            cursor.close()
