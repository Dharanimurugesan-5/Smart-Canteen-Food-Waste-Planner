"""Beginner-friendly MySQL database creator and seeder for ML-05."""

from __future__ import annotations

import os
import sys

import mysql.connector
from dotenv import load_dotenv

from backend.app import create_app
from backend.extensions import db
from backend.services.seed_service import seed_database


def main() -> None:
    load_dotenv()
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = int(os.getenv("MYSQL_PORT", "3306"))
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASSWORD", "")
    database = os.getenv("MYSQL_DATABASE", "smart_canteen_db")

    if not password or password == "YOUR_MYSQL_ROOT_PASSWORD_HERE":
        print(
            "[SETUP NEEDED] Please copy `.env.example` to `.env` and set your actual "
            "MYSQL_PASSWORD before running `python -m database.init_db`."
        )
        sys.exit(1)

    try:
        conn = mysql.connector.connect(host=host, port=port, user=user, password=password)
        cursor = conn.cursor()
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{database}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        )
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as exc:
        print(f"[MYSQL CONNECTION ERROR] Could not connect to MySQL at {host}:{port} as '{user}': {exc}")
        print("Ensure MySQL80 Windows service is running and `.env` credentials are correct.")
        sys.exit(1)

    app = create_app()
    with app.app_context():
        db.create_all()
        summary = seed_database()
        print("MySQL database initialized and seeded successfully:")
        print(summary)


if __name__ == "__main__":
    main()
