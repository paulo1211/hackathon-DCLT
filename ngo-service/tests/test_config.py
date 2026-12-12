import pytest
from config import Config, ConfigError


def test_from_env_defaults(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://x")
    for var in ("PORT", "DB_POOL_MIN", "DB_POOL_MAX"):
        monkeypatch.delenv(var, raising=False)
    cfg = Config.from_env()
    assert cfg.port == 8081 and cfg.db_pool_max == 10


@pytest.mark.parametrize(
    "env",
    [
        {"DATABASE_URL": ""},
        {"DATABASE_URL": "x", "PORT": "abc"},
        {"DATABASE_URL": "x", "DB_POOL_MAX": "0"},
        {"DATABASE_URL": "x", "DB_POOL_MIN": "5", "DB_POOL_MAX": "2"},
    ],
)
def test_from_env_errors(monkeypatch, env):
    for var in ("PORT", "DB_POOL_MIN", "DB_POOL_MAX"):
        monkeypatch.delenv(var, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    with pytest.raises(ConfigError):
        Config.from_env()
