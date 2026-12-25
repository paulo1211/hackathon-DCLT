"""API de inscrição de voluntários nas ONGs."""

import logging
import sys
import time

from config import Config, ConfigError
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request
from flask.json.provider import DefaultJSONProvider
from logging_setup import SERVICE_NAME, setup_logging
from opentelemetry import metrics
from repository import DuplicateVolunteerError, InvalidPageTokenError, VolunteerRepository
from telemetry import setup_telemetry
from validation import parse_limit, validate_volunteer
from werkzeug.exceptions import HTTPException

log = logging.getLogger(SERVICE_NAME)

HEALTH_PATHS = {"/health", "/health/live", "/health/ready"}


class _JSONProvider(DefaultJSONProvider):
    ensure_ascii = False
    sort_keys = False


class _Flask(Flask):
    json_provider_class = _JSONProvider


def create_app(repository=None, config: Config | None = None) -> Flask:
    if config is None:
        config = Config.from_env()
    setup_logging(config.log_level)

    if repository is None:
        repository = VolunteerRepository(config.table_name, config.region, config.ngo_index)

    app = _Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    app.extensions["repository"] = repository
    setup_telemetry(SERVICE_NAME, app)
    created_counter = metrics.get_meter(SERVICE_NAME).create_counter(
        "volunteers.registered", unit="{volunteer}", description="Voluntários inscritos"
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
            log.warning("readiness: DynamoDB indisponível", extra={"error": str(exc)})
            return jsonify({"status": "unavailable", "service": SERVICE_NAME, "checks": {"dynamodb": "down"}}), 503
        return jsonify({"status": "ok", "service": SERVICE_NAME, "checks": {"dynamodb": "up"}})

    @app.post("/volunteers")
    def register_volunteer():
        data = request.get_json(silent=True)
        if data is None:
            return jsonify({"error": "Payload inválido: envie um objeto JSON"}), 400
        volunteer, errors = validate_volunteer(data)
        if errors:
            return jsonify({"error": "Dados inválidos", "fields": errors}), 400
        try:
            item = repository.register(volunteer)
        except DuplicateVolunteerError:
            return jsonify({"error": "Voluntário já inscrito nesta ONG"}), 409
        created_counter.add(1)
        log.info("voluntário inscrito", extra={"volunteer_id": item["volunteer_id"], "ngo_id": item["ngo_id"]})
        return jsonify(item), 201

    @app.get("/volunteers/<int:ngo_id>")
    def get_volunteers_by_ngo(ngo_id: int):
        if ngo_id <= 0:
            return jsonify({"error": "ngo_id deve ser um inteiro positivo"}), 400
        try:
            limit = parse_limit(request.args.get("limit"))
            items, next_token = repository.list_by_ngo(ngo_id, limit, request.args.get("page_token"))
        except (ValueError, InvalidPageTokenError) as exc:
            return jsonify({"error": str(exc)}), 400
        response = jsonify(items)
        # o corpo continua sendo uma lista; o token da próxima página vai no header
        if next_token:
            response.headers["X-Next-Page-Token"] = next_token
        return response, 200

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
