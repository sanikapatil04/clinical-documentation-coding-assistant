"""
Database migration & data-portability utilities.

Subcommands:
  copy-sqlite-to-postgres : Copy all rows from clinical_doc_dev.db (SQLite)
                            into the configured PostgreSQL database, preserving IDs.
  status                  : Report which engine is active and row counts.

Usage (from repo root, backend venv python):
  python backend/scripts/db_migrate.py status
  python backend/scripts/db_migrate.py copy-sqlite-to-postgres
"""
import os
import sys
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent
sys.path.insert(0, str(ROOT_DIR))

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv(ROOT_DIR / ".env")

SQLITE_PATH = ROOT_DIR / "clinical_doc_dev.db"

TABLES = [
    "users", "patients", "clinical_notes", "clinical_entities",
    "icd10_directory", "note_icd_suggestions", "clinical_feedback", "audit_logs",
]
BOOL_COLS = {"is_active", "is_negated", "is_department_accepted", "is_coding_accepted"}

PG_PARAMS = dict(
    dbname=os.getenv("DB_NAME", "clinical_doc_db"),
    user=os.getenv("DB_USER", "clinical_user"),
    password=os.getenv("DB_PASSWORD", ""),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", 5433)),
    connect_timeout=3,
)


def sqlite_conn():
    conn = sqlite3.connect(str(SQLITE_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def pg_conn():
    return psycopg2.connect(**PG_PARAMS)


def copy_sqlite_to_postgres():
    lite = sqlite_conn()
    pg = pg_conn()
    try:
        with pg.cursor() as cur:
            for table in TABLES:
                cols = [r[1] for r in lite.execute(f"PRAGMA table_info({table})")]
                rows = lite.execute(f"SELECT * FROM {table}").fetchall()
                if not rows:
                    print(f"  {table}: 0 rows (skipped)")
                    continue
                # Clear target only if it already has rows? We preserve existing
                # PG rows by skipping tables that are non-empty, unless --force.
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                existing = cur.fetchone()[0]
                if existing:
                    print(f"  {table}: target already has {existing} rows — skipping (use TRUNCATE manually if a full refresh is intended)")
                    continue
                placeholders = ",".join(["%s"] * len(cols))
                collist = ",".join(cols)
                for row in rows:
                    vals = []
                    for c, v in zip(cols, row):
                        if c in BOOL_COLS and v is not None:
                            v = bool(v)
                        vals.append(v)
                    cur.execute(f"INSERT INTO {table} ({collist}) VALUES ({placeholders})", vals)
                pg.commit()
                print(f"  {table}: copied {len(rows)} rows")
        print("Migration complete.")
    finally:
        lite.close()
        pg.close()


def status():
    lite = sqlite_conn()
    print("SQLite (clinical_doc_dev.db):")
    for t in TABLES:
        try:
            c = lite.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            print(f"  {t}: {c}")
        except Exception as e:
            print(f"  {t}: error {e}")
    lite.close()
    try:
        pg = pg_conn()
        with pg.cursor(cursor_factory=RealDictCursor) as cur:
            print("PostgreSQL:")
            for t in TABLES:
                cur.execute(f"SELECT COUNT(*) AS c FROM {t}")
                print(f"  {t}: {cur.fetchone()['c']}")
        pg.close()
    except Exception as e:
        print(f"PostgreSQL: unreachable ({e})")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "copy-sqlite-to-postgres":
        copy_sqlite_to_postgres()
    elif cmd == "status":
        status()
    else:
        print(__doc__)
        sys.exit(1)
