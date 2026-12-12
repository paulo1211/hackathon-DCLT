import re
from typing import Any

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# tamanho máximo de cada campo, igual ao VARCHAR da tabela
NGO_FIELDS = {"name": 150, "email": 100, "cause": 100, "city": 100}


def validate_ngo(data: Any) -> tuple[dict[str, str], dict[str, str]]:
    if not isinstance(data, dict):
        return {}, {"_": "o corpo deve ser um objeto JSON"}

    clean: dict[str, str] = {}
    errors: dict[str, str] = {}
    for field, max_len in NGO_FIELDS.items():
        value = data.get(field)
        if value is None:
            errors[field] = "é obrigatório"
            continue
        if not isinstance(value, str):
            errors[field] = "deve ser texto"
            continue
        value = value.strip()
        if not value:
            errors[field] = "é obrigatório"
        elif len(value) > max_len:
            errors[field] = f"deve ter no máximo {max_len} caracteres"
        else:
            clean[field] = value

    if "email" in clean:
        clean["email"] = clean["email"].lower()
        if not EMAIL_RE.match(clean["email"]):
            errors["email"] = "formato de e-mail inválido"

    return clean, errors


def parse_pagination(args, default_limit: int = 50, max_limit: int = 100) -> tuple[int, int]:
    try:
        limit = int(args.get("limit", default_limit))
        offset = int(args.get("offset", 0))
    except (TypeError, ValueError) as exc:
        raise ValueError("limit e offset devem ser inteiros") from exc
    if not 1 <= limit <= max_limit:
        raise ValueError(f"limit deve estar entre 1 e {max_limit}")
    if offset < 0:
        raise ValueError("offset não pode ser negativo")
    return limit, offset
