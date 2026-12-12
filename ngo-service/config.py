import os
from dataclasses import dataclass


class ConfigError(ValueError):
    pass


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} deve ser um inteiro (recebido {raw!r})") from exc
    if value <= 0:
        raise ConfigError(f"{name} deve ser positivo (recebido {raw!r})")
    return value


@dataclass(frozen=True)
class Config:
    database_url: str
    port: int = 8081
    log_level: str = "INFO"
    db_pool_min: int = 1
    db_pool_max: int = 10
    db_connect_timeout: int = 3

    @classmethod
    def from_env(cls) -> "Config":
        database_url = os.getenv("DATABASE_URL", "").strip()
        if not database_url:
            raise ConfigError("DATABASE_URL não definida")
        cfg = cls(
            database_url=database_url,
            port=_int_env("PORT", 8081),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            db_pool_min=_int_env("DB_POOL_MIN", 1),
            db_pool_max=_int_env("DB_POOL_MAX", 10),
            db_connect_timeout=_int_env("DB_CONNECT_TIMEOUT", 3),
        )
        if cfg.db_pool_min > cfg.db_pool_max:
            raise ConfigError("DB_POOL_MIN não pode ser maior que DB_POOL_MAX")
        return cfg
