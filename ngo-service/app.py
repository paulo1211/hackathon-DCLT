"""API de cadastro de ONGs."""

import logging
import sys
import time
from datetime import date, datetime

from config import Config, ConfigError
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request
from flask.json.provider import DefaultJSONProvider
from logging_setup import SERVICE_NAME, setup_logging
from opentelemetry import metrics
from repository import DuplicateEmailError, NgoRepository
from telemetry import setup_telemetry
from validation import parse_pagination, validate_ngo
from werkzeug.exceptions import HTTPException

log = logging.getLogger(SERVICE_NAME)


class IsoJSONProvider(DefaultJSONProvider):
    # datas em ISO 8601, como no donation-service

    ensure_ascii = False
    sort_keys = False

    @staticmethod
    def default(o):
        if isinstance(o, datetime | date):
            return o.isoformat()
        return DefaultJSONProvider.default(o)


HEALTH_PATHS = {"/health", "/health/live", "/health/ready"}


class _Flask(Flask):
    json_provider_class = IsoJSONProvider


def create_app(repository=None, config: Config | None = None) -> Flask:
    if config is None:
        config = Config.from_env()
    setup_logging(config.log_level)

    if repository is None:
        repository = NgoRepository(
            config.database_url,
            minconn=config.db_pool_min,
            maxconn=config.db_pool_max,
            connect_timeout=config.db_connect_timeout,
        )

    app = _Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    app.extensions["repository"] = repository
    setup_telemetry(SERVICE_NAME, app)
    created_counter = metrics.get_meter(SERVICE_NAME).create_counter(
        "ngos.created", unit="{ngo}", description="ONGs cadastradas"
    )

    @app.before_request
    def _start_timer():
        g.start = time.perf_counter()

    @app.after_request
    def _log_request(response):
        if request.path not in HEALTH_PATHS:
            duration_ms = round((time.perf_counter() - g.get("start", time.perf_counter())) * 1000, 3)
            level = logging.ERROR if response.status_code >= 500 else logging.INFO
            log.log(
                level,
                "request",
                extra={
                    "method": request.method,
                    "path": request.path,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                },
            )
        return response

    @app.get("/health")
    @app.get("/health/live")
    def liveness():
        return jsonify({"status": "ok", "service": SERVICE_NAME})

    @app.get("/health/ready")
    def readiness():
        try:
            repository.ping()
        except Exception as exc:
            log.warning("readiness: banco indisponível", extra={"error": str(exc)})
            return jsonify({"status": "unavailable", "service": SERVICE_NAME, "checks": {"database": "down"}}), 503
        return jsonify({"status": "ok", "service": SERVICE_NAME, "checks": {"database": "up"}})

    @app.post("/ngos")
    def create_ngo():
        data = request.get_json(silent=True)
        if data is None:
            return jsonify({"error": "Payload inválido: envie um objeto JSON"}), 400
        ngo, errors = validate_ngo(data)
        if errors:
            return jsonify({"error": "Dados inválidos", "fields": errors}), 400
        try:
            created = repository.create(ngo)
        except DuplicateEmailError:
            return jsonify({"error": "E-mail já cadastrado"}), 409
        created_counter.add(1)
        log.info("ONG cadastrada", extra={"ngo_id": created["id"]})
        return jsonify(created), 201

    @app.get("/ngos")
    def list_ngos():
        try:
            limit, offset = parse_pagination(request.args)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(repository.list(limit, offset)), 200

    @app.get("/ngos/<int:ngo_id>")
    def get_ngo(ngo_id: int):
        ngo = repository.get(ngo_id)
        if ngo is None:
            return jsonify({"error": "ONG não encontrada"}), 404
        return jsonify(ngo), 200

    @app.errorhandler(HTTPException)
    def _http_error(exc: HTTPException):
        return jsonify({"error": exc.description}), exc.code

    @app.errorhandler(Exception)
    def _unhandled(exc: Exception):
        log.exception("erro não tratado", extra={"path": request.path})
        return jsonify({"error": "Erro interno"}), 500

    return app


def _build_default_app() -> Flask:
    load_dotenv()
    try:
        return create_app()
    except ConfigError as exc:
        setup_logging()
        log.critical("configuração inválida", extra={"error": str(exc)})
        sys.exit(1)


# usado pelo gunicorn (app:app)
app = _build_default_app()

if __name__ == "__main__":
    # servidor de desenvolvimento; dentro do contêiner precisa ouvir em todas as interfaces
    app.run(host="0.0.0.0", port=Config.from_env().port)  # nosec B104
