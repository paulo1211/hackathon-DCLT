import base64
import binascii
import json
import logging
import threading
import time
import uuid
from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key
from botocore.config import Config as BotoConfig
from botocore.exceptions import ClientError

log = logging.getLogger(__name__)

# O volunteer_id é um UUIDv5 de ngo_id + e-mail. Junto com o put_item condicional, isso impede
# inscrever o mesmo e-mail duas vezes na mesma ONG (ver ADR 0004).
VOLUNTEER_NAMESPACE = uuid.UUID("6f1f3a52-3c1e-4d55-9b7a-5d1e0f2c9a10")

BOTO_CONFIG = BotoConfig(
    connect_timeout=2,
    read_timeout=3,
    retries={"max_attempts": 3, "mode": "standard"},
)


class DuplicateVolunteerError(Exception):
    pass


class InvalidPageTokenError(ValueError):
    pass


def volunteer_id_for(ngo_id: int, email: str) -> str:
    return str(uuid.uuid5(VOLUNTEER_NAMESPACE, f"{ngo_id}:{email.lower()}"))


def _plain(value: Any) -> Any:
    # o DynamoDB devolve números como Decimal
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def encode_page_token(last_key: dict | None) -> str | None:
    if not last_key:
        return None
    raw = json.dumps(_plain(last_key), separators=(",", ":"), sort_keys=True)
    return base64.urlsafe_b64encode(raw.encode()).decode()


def decode_page_token(token: str | None) -> dict | None:
    if not token:
        return None
    try:
        key = json.loads(base64.urlsafe_b64decode(token.encode()))
    except (binascii.Error, ValueError, UnicodeDecodeError) as exc:
        raise InvalidPageTokenError("page_token inválido") from exc
    if not isinstance(key, dict) or not {"volunteer_id", "ngo_id"} <= key.keys():
        raise InvalidPageTokenError("page_token inválido")
    return key


class VolunteerRepository:
    def __init__(self, table_name: str, region: str, ngo_index: str, ping_cache_seconds: float = 15.0):
        self._table_name = table_name
        self._region = region
        self._ngo_index = ngo_index
        self._ping_cache_seconds = ping_cache_seconds
        self._last_ok_ping = 0.0
        self._lock = threading.Lock()
        self._table = None

    @property
    def table(self):
        # criado no primeiro uso, para o processo subir mesmo sem acesso à AWS
        if self._table is None:
            with self._lock:
                if self._table is None:
                    resource = boto3.resource("dynamodb", region_name=self._region, config=BOTO_CONFIG)
                    self._table = resource.Table(self._table_name)
        return self._table

    def ping(self) -> None:
        # cache curto para não chamar DescribeTable a cada probe
        now = time.monotonic()
        if now - self._last_ok_ping < self._ping_cache_seconds:
            return
        status = self.table.meta.client.describe_table(TableName=self._table_name)["Table"]["TableStatus"]
        if status not in ("ACTIVE", "UPDATING"):
            raise RuntimeError(f"tabela {self._table_name} com status {status}")
        self._last_ok_ping = now

    def register(self, volunteer: dict) -> dict:
        item = {
            "volunteer_id": volunteer_id_for(volunteer["ngo_id"], volunteer["email"]),
            "name": volunteer["name"],
            "email": volunteer["email"],
            "ngo_id": volunteer["ngo_id"],
            "registered_at": str(int(time.time())),
        }
        try:
            self.table.put_item(Item=item, ConditionExpression="attribute_not_exists(volunteer_id)")
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                raise DuplicateVolunteerError(item["volunteer_id"]) from exc
            raise
        return item

    def list_by_ngo(self, ngo_id: int, limit: int, page_token: str | None = None) -> tuple[list[dict], str | None]:
        params: dict[str, Any] = {
            "IndexName": self._ngo_index,
            "KeyConditionExpression": Key("ngo_id").eq(ngo_id),
            "Limit": limit,
        }
        start_key = decode_page_token(page_token)
        if start_key is not None:
            if start_key["ngo_id"] != ngo_id:
                raise InvalidPageTokenError("page_token não pertence a esta ONG")
            params["ExclusiveStartKey"] = start_key
        response = self.table.query(**params)
        items = [_plain(item) for item in response.get("Items", [])]
        return items, encode_page_token(response.get("LastEvaluatedKey"))
