import re
from typing import Any

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_NAME = 150
MAX_EMAIL = 254
MAX_NGO_ID = 2**31 - 1


def parse_ngo_id(value: Any) -> int | None:
    # o código original aceitava "1" além de 1
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        ngo_id = value
    elif isinstance(value, str) and value.strip().isdigit():
        ngo_id = int(value.strip())
    else:
        return None
    return ngo_id if 0 < ngo_id <= MAX_NGO_ID else None


def validate_volunteer(data: Any) -> tuple[dict[str, Any], dict[str, str]]:
    if not isinstance(data, dict):
        return {}, {"_": "o corpo deve ser um objeto JSON"}

    clean: dict[str, Any] = {}
    errors: dict[str, str] = {}

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        errors["name"] = "é obrigatório"
    elif len(name.strip()) > MAX_NAME:
        errors["name"] = f"deve ter no máximo {MAX_NAME} caracteres"
    else:
        clean["name"] = name.strip()

    email = data.get("email")
    if not isinstance(email, str) or not email.strip():
        errors["email"] = "é obrigatório"
    else:
        email = email.strip().lower()
        if len(email) > MAX_EMAIL or not EMAIL_RE.match(email):
            errors["email"] = "formato de e-mail inválido"
        else:
            clean["email"] = email

    ngo_id = parse_ngo_id(data.get("ngo_id"))
    if ngo_id is None:
        errors["ngo_id"] = "deve ser um inteiro positivo"
    else:
        clean["ngo_id"] = ngo_id

    return clean, errors


def parse_limit(raw: str | None, default: int = 50, maximum: int = 100) -> int:
    if raw is None:
        return default
    try:
        limit = int(raw)
    except ValueError as exc:
        raise ValueError(f"limit deve ser um inteiro entre 1 e {maximum}") from exc
    if not 1 <= limit <= maximum:
        raise ValueError(f"limit deve ser um inteiro entre 1 e {maximum}")
    return limit
