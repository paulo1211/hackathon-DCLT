import logging
import threading
from contextlib import contextmanager

import psycopg2
from psycopg2 import errors as pg_errors
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool

log = logging.getLogger(__name__)

# Consultas fixas, sem montar SQL em tempo de execução; os valores vão sempre como parâmetros.
_INSERT = (
    "INSERT INTO ngos (name, email, cause, city) VALUES (%s, %s, %s, %s) "
    "RETURNING id, name, email, cause, city, created_at"
)
_LIST = "SELECT id, name, email, cause, city, created_at FROM ngos ORDER BY id DESC LIMIT %s OFFSET %s"
_GET = "SELECT id, name, email, cause, city, created_at FROM ngos WHERE id = %s"


class DuplicateEmailError(Exception):
    pass


class NgoRepository:
    def __init__(self, dsn: str, minconn: int = 1, maxconn: int = 10, connect_timeout: int = 3):
        self._dsn = dsn
        self._minconn = minconn
        self._maxconn = maxconn
        self._connect_timeout = connect_timeout
        self._pool: ThreadedConnectionPool | None = None
        self._lock = threading.Lock()

    # O pool só é criado no primeiro uso. Assim o processo sobe mesmo com o banco fora,
    # e o readiness fica em 503 até ele voltar.
    def _get_pool(self) -> ThreadedConnectionPool:
        if self._pool is None:
            with self._lock:
                if self._pool is None:
                    self._pool = ThreadedConnectionPool(
                        self._minconn,
                        self._maxconn,
                        dsn=self._dsn,
                        connect_timeout=self._connect_timeout,
                        # na conexão, e não em cada cursor(): um cursor_factory passado no cursor()
                        # escapa da instrumentação do OpenTelemetry e a consulta some do trace
                        cursor_factory=RealDictCursor,
                    )
                    log.info("pool de conexões com o PostgreSQL inicializado")
        return self._pool

    @contextmanager
    def _connection(self):
        pool = self._get_pool()
        conn = pool.getconn()
        broken = False
        try:
            yield conn
            conn.commit()
        except (psycopg2.OperationalError, psycopg2.InterfaceError):
            # conexão quebrada (banco reiniciou, por exemplo) não volta para o pool
            broken = True
            raise
        except Exception:
            conn.rollback()
            raise
        finally:
            pool.putconn(conn, close=broken or bool(conn.closed))

    def ping(self) -> None:
        with self._connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")

    def create(self, ngo: dict) -> dict:
        try:
            with self._connection() as conn, conn.cursor() as cur:
                cur.execute(
                    _INSERT,
                    (ngo["name"], ngo["email"], ngo["cause"], ngo["city"]),
                )
                return dict(cur.fetchone())
        except pg_errors.UniqueViolation as exc:
            raise DuplicateEmailError(ngo["email"]) from exc

    def list(self, limit: int, offset: int) -> list[dict]:
        with self._connection() as conn, conn.cursor() as cur:
            cur.execute(
                _LIST,
                (limit, offset),
            )
            return [dict(row) for row in cur.fetchall()]

    def get(self, ngo_id: int) -> dict | None:
        with self._connection() as conn, conn.cursor() as cur:
            cur.execute(_GET, (ngo_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def close(self) -> None:
        if self._pool is not None:
            self._pool.closeall()
