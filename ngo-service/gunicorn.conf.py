import os

bind = f"0.0.0.0:{os.getenv('PORT', '8081')}"

# threads por worker não pode passar de DB_POOL_MAX
worker_class = "gthread"
workers = int(os.getenv("GUNICORN_WORKERS", "2"))
threads = int(os.getenv("GUNICORN_THREADS", "4"))

timeout = int(os.getenv("GUNICORN_TIMEOUT", "30"))
# precisa ser menor que o terminationGracePeriodSeconds do pod
graceful_timeout = int(os.getenv("GUNICORN_GRACEFUL_TIMEOUT", "20"))
keepalive = 5

max_requests = 2000
max_requests_jitter = 200

# o socket de controle do gunicorn fica em $HOME, que é somente leitura no contêiner
control_socket_disable = True

accesslog = None  # o log de request (JSON) é emitido pela aplicação
errorlog = "-"
logconfig_dict = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "pythonjsonlogger.json.JsonFormatter",
            "fmt": "%(asctime)s %(levelname)s %(name)s %(message)s",
            "rename_fields": {"asctime": "time", "levelname": "level", "name": "logger"},
            "static_fields": {"service": os.getenv("OTEL_SERVICE_NAME", "ngo-service")},
        }
    },
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "json", "stream": "ext://sys.stdout"}},
    "loggers": {"gunicorn.error": {"handlers": ["console"], "level": "INFO", "propagate": False}},
}
loglevel = os.getenv("LOG_LEVEL", "info").lower()

# /dev/shm porque o sistema de arquivos do contêiner vai ser somente leitura
worker_tmp_dir = "/dev/shm"  # noqa: S108  # nosec B108
