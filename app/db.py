
import os
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

# Load environment configuration
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


def get_connection():
    """Create and return a SQL Server database connection."""

    driver = os.getenv(
        "DB_DRIVER",
        "ODBC Driver 18 for SQL Server"
    )

    server = os.getenv(
        "DB_SERVER",
        r"localhost\SQLEXPRESS"
    )

    database = os.getenv(
        "DB_DATABASE",
        "AI_Freelance_Hub"
    )

    trust_certificate = os.getenv(
        "DB_TRUST_SERVER_CERTIFICATE",
        "yes"
    )

    connection_string = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        "Trusted_Connection=yes;"
        "Encrypt=yes;"
        f"TrustServerCertificate={trust_certificate};"
    )

    return pyodbc.connect(
        connection_string,
        timeout=5
    )
