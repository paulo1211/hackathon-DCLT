import os

# app.py cria a aplicação no import; como o pool é lazy, esse DSN nunca é usado
os.environ.setdefault("DATABASE_URL", "postgres://test:test@localhost:1/test")

import pytest
from app import create_app
from config import Config
from repository import DuplicateEmailError


class FakeRepository:
    def __init__(self):
        self.ngos: list[dict] = []
        self.ping_error: Exception | None = None
        self.fail_with: Exception | None = None
        self.last_page = None

    def ping(self):
        if self.ping_error:
            raise self.ping_error

    def create(self, ngo):
        if self.fail_with:
            raise self.fail_with
        if any(n["email"] == ngo["email"] for n in self.ngos):
            raise DuplicateEmailError(ngo["email"])
        row = {"id": len(self.ngos) + 1, **ngo, "created_at": "2026-01-01T00:00:00+00:00"}
        self.ngos.append(row)
        return row

    def list(self, limit, offset):
        if self.fail_with:
            raise self.fail_with
        self.last_page = (limit, offset)
        return list(reversed(self.ngos))[offset : offset + limit]

    def get(self, ngo_id):
        return next((n for n in self.ngos if n["id"] == ngo_id), None)


@pytest.fixture
def repo():
    return FakeRepository()


@pytest.fixture
def client(repo):
    app = create_app(repository=repo, config=Config(database_url="postgres://fake"))
    return app.test_client()
