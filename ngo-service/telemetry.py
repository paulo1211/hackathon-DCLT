"""OpenTelemetry: traces, métricas e logs exportados por OTLP.

Só liga com OTEL_EXPORTER_OTLP_ENDPOINT definida. Sem ela (testes, execução local sem coletor) os
providers continuam no-op. O gunicorn não usa preload_app, então cada worker importa a aplicação
depois do fork e cria os próprios exporters.
"""

import logging
import os

from opentelemetry import metrics, trace

_enabled = False


def telemetry_enabled() -> bool:
    if os.getenv("OTEL_SDK_DISABLED", "").lower() == "true":
        return False
    return bool(os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"))


def setup_telemetry(service_name: str, app) -> None:
    global _enabled
    if _enabled or not telemetry_enabled():
        return

    from opentelemetry.exporter.otlp.proto.http.log_exporter import OTLPLogExporter
    from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.flask import FlaskInstrumentor
    from opentelemetry.instrumentation.logging.handler import LoggingHandler
    from opentelemetry.logs import set_logger_provider
    from opentelemetry.sdk.logs import LoggerProvider
    from opentelemetry.sdk.logs.export import BatchLogRecordProcessor
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    # OTEL_SERVICE_NAME e OTEL_RESOURCE_ATTRIBUTES, quando definidas, têm precedência
    resource = Resource.create({"service.name": service_name, "service.version": os.getenv("SERVICE_VERSION", "dev")})

    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(tracer_provider)

    metrics.set_meter_provider(
        MeterProvider(resource=resource, metric_readers=[PeriodicExportingMetricReader(OTLPMetricExporter())])
    )

    logger_provider = LoggerProvider(resource=resource)
    logger_provider.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
    set_logger_provider(logger_provider)
    logging.getLogger().addHandler(LoggingHandler(logger_provider=logger_provider))

    from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor

    # spans das consultas; o pool é criado só no primeiro uso, então isto vem antes
    Psycopg2Instrumentor().instrument(enable_commenter=False, skip_dep_check=True)
    FlaskInstrumentor().instrument_app(app, excluded_urls="health")
    _enabled = True


class TraceContextFilter(logging.Filter):
    """Põe trace_id e span_id no log JSON, para ir do log ao trace."""

    def filter(self, record: logging.LogRecord) -> bool:
        ctx = trace.get_current_span().get_span_context()
        if ctx.is_valid:
            record.trace_id = format(ctx.trace_id, "032x")
            record.span_id = format(ctx.span_id, "016x")
        return True
