"""Kết nối PostgreSQL và khởi tạo schema."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "etl" / "schema.sql"

load_dotenv(ROOT / ".env")


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", "postgresql://tranly@localhost:5432/ninhbinh_trip")


def get_conn() -> psycopg.Connection:
    return psycopg.connect(get_database_url())


def ensure_database() -> None:
    """Tạo database ninhbinh_trip nếu chưa tồn tại (trên Postgres cục bộ)."""
    url = get_database_url()
    db_name = url.rsplit("/", 1)[-1].split("?")[0]
    admin_url = url.rsplit("/", 1)[0] + "/postgres"
    with psycopg.connect(admin_url, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (db_name,)
        ).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{db_name}"')
            print(f"Created database {db_name}")


def init_schema(reset: bool = False) -> None:
    ensure_database()
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_conn() as conn:
        if reset:
            conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
        conn.execute(sql)
        conn.commit()
    print(f"Initialized schema from {SCHEMA_PATH.name} (reset={reset})")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", action="store_true", help="Tạo DB và nạp schema")
    parser.add_argument("--reset", action="store_true", help="Xoá schema cũ và nạp lại từ đầu")
    args = parser.parse_args()
    if args.reset:
        init_schema(reset=True)
    elif args.init:
        init_schema(reset=False)


if __name__ == "__main__":
    main()
