import os
from dataclasses import dataclass


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    table_name: str
    region: str = "us-east-1"
    ngo_index: str = "ngo_id-index"
    port: int = 8083
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> "Config":
        table = os.getenv("AWS_DYNAMODB_TABLE", "").strip()
        if not table:
            raise ConfigError("AWS_DYNAMODB_TABLE não definida")
        raw_port = os.getenv("PORT", "8083")
        try:
            port = int(raw_port)
        except ValueError as exc:
            raise ConfigError(f"PORT deve ser um inteiro (recebido {raw_port!r})") from exc
        return cls(
            table_name=table,
            region=os.getenv("AWS_REGION", "us-east-1"),
            ngo_index=os.getenv("AWS_DYNAMODB_NGO_INDEX", "ngo_id-index"),
            port=port,
            log_level=os.getenv("LOG_LEVEL", "INFO"),
        )
