"""Aplica as migrações de db/migrations que ainda não rodaram. Uso: python migrate.py"""

import logging
import os
import sys
import time
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from logging_setup import setup_logging

log = logging.getLogger("ngo-service.migrate")

MIGRATIONS_DIR = Path(__file__).parent / "db" / "migrations"
LOCK_ID = 727_002  # advisory lock contra migrações simultâneas


def connect_with_retry(dsn: str, timeout_s: int = 60):
    deadline = time.monotonic() + timeout_s
    delay = 0.5
    while True:
        try:
            return psycopg2.connect(dsn, connect_timeout=3)
        except psycopg2.OperationalError as exc:
            if time.monotonic() > deadline:
                raise
            log.warning("banco indisponível; nova tentativa", extra={"retry_in": delay, "error": str(exc)})
            time.sleep(delay)
            delay = min(delay * 2, 5)


def run_migrations(dsn: str, migrations_dir: Path = MIGRATIONS_DIR) -> list[str]:
    applied: list[str] = []
    conn = connect_with_retry(dsn)
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_lock(%s)", (LOCK_ID,))
            cur.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                " version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
            )
        try:
            for path in sorted(migrations_dir.glob("*.sql")):
                version = path.stem
                with conn.cursor() as cur:
                    cur.execute("SELECT 1 FROM schema_migrations WHERE version = %s", (version,))
                    if cur.fetchone():
                        continue
                conn.autocommit = False
                try:
                    with conn.cursor() as cur:
                        cur.execute(path.read_text(encoding="utf-8"))
                        cur.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (version,))
                    conn.commit()
                except Exception:
                    conn.rollback()
                    raise
                finally:
                    conn.autocommit = True
                applied.append(version)
                log.info("migração aplicada", extra={"version": version})
        finally:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_unlock(%s)", (LOCK_ID,))
    finally:
        conn.close()
    return applied


def main() -> int:
    load_dotenv()
    setup_logging(os.getenv("LOG_LEVEL", "INFO"))
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        log.critical("DATABASE_URL não definida")
        return 1
    try:
        run_migrations(dsn)
    except Exception:
        log.exception("falha ao aplicar migrações")
        return 1
    log.info("migrações concluídas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
