import os
import mysql.connector


def get_connection():
    """
    Establishes a MySQL database connection using parameterized configuration.
    Falls back to default local development credentials.
    """
    try:
        connection = mysql.connector.connect(
            host=os.environ.get("DB_HOST", "localhost"),
            user=os.environ.get("DB_USER", "root"),
            password=os.environ.get("DB_PASSWORD", "Root@0730"),
            database=os.environ.get("DB_NAME", "heart_disease_db"),
            autocommit=False
        )
        return connection
    except mysql.connector.Error as err:
        print(f"[DATABASE ERROR] Connection to MySQL failed: {err.msg}")
        raise