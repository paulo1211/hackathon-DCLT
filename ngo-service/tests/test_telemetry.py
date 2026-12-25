import json
import logging

import telemetry
from logging_setup import setup_logging
from opentelemetry.sdk.trace import TracerProvider


def test_disabled_without_endpoint(monkeypatch):
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    assert not telemetry.telemetry_enabled()
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://coletor:4318")
    assert telemetry.telemetry_enabled()
    monkeypatch.setenv("OTEL_SDK_DISABLED", "true")
    assert not telemetry.telemetry_enabled()


def test_logs_carry_trace_id(capsys):
    setup_logging("INFO")
    log = logging.getLogger("teste")
    tracer = TracerProvider().get_tracer("teste")
    with tracer.start_as_current_span("x") as span:
        log.info("com trace")
    log.info("sem trace")

    lines = [json.loads(line) for line in capsys.readouterr().out.strip().splitlines()]
    with_trace, without_trace = lines[-2], lines[-1]
    assert with_trace["trace_id"] == format(span.get_span_context().trace_id, "032x")
    assert with_trace["span_id"] == format(span.get_span_context().span_id, "016x")
    assert "trace_id" not in without_trace
