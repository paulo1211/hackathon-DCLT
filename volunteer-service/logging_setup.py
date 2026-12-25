import logging
import sys

from pythonjsonlogger.json import JsonFormatter
from telemetry import TraceContextFilter

SERVICE_NAME = "volunteer-service"


class _ServiceFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.service = SERVICE_NAME
        return True


def setup_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        JsonFormatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s %(service)s",
            rename_fields={"asctime": "time", "levelname": "level", "name": "logger"},
            json_ensure_ascii=False,
        )
    )
    handler.addFilter(_ServiceFilter())
    handler.addFilter(TraceContextFilter())

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())
    for name in ("gunicorn.error",):
        gl = logging.getLogger(name)
        gl.handlers = [handler]
        gl.propagate = False
    # o log de acesso do gunicorn é substituído pelo log de request da aplicação
    logging.getLogger("gunicorn.access").disabled = True
