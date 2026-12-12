"""Só roda com TEST_DATABASE_URL definida."""

import os

import psycopg2
import pytest
from migrate import run_migrations
from repository import DuplicateEmailError, NgoRepository

DSN = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DSN, reason="TEST_DATABASE_URL não definida")


@pytest.fixture
def repository():
    with psycopg2.connect(DSN) as conn, conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS ngos, schema_migrations")
    first = run_migrations(DSN)
    assert first == ["001_create_ngos", "002_seed_ngos", "003_normalize_email"]
    assert run_migrations(DSN) == []  # segunda execução não reaplica nada
    repo = NgoRepository(DSN, maxconn=4)
    yield repo
    repo.close()


def test_seed_and_crud(repository):
    seeded = repository.list(limit=10, offset=0)
    assert {n["email"] for n in seeded} == {"contato@anjosdepatas.org", "info@educamais.org"}

    created = repository.create({"name": "N", "email": "n@x.org", "cause": "C", "city": "SP"})
    assert created["id"] > 0 and created["created_at"] is not None
    assert repository.get(created["id"])["email"] == "n@x.org"
    assert repository.list(limit=1, offset=0)[0]["id"] == created["id"]

    with pytest.raises(DuplicateEmailError):
        repository.create({"name": "N2", "email": "n@x.org", "cause": "C", "city": "SP"})


def test_ping_and_lazy_pool_with_db_down():
    repo = NgoRepository("postgres://x:y@127.0.0.1:1/none", connect_timeout=1)
    with pytest.raises(psycopg2.OperationalError):
        repo.ping()
