package main

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/propagation"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"
	"go.opentelemetry.io/otel/sdk/trace/tracetest"
	"go.opentelemetry.io/otel/trace"
)

func withRecorder(t *testing.T) *tracetest.SpanRecorder {
	t.Helper()
	rec := tracetest.NewSpanRecorder()
	prevTP, prevProp := otel.GetTracerProvider(), otel.GetTextMapPropagator()
	otel.SetTracerProvider(sdktrace.NewTracerProvider(sdktrace.WithSpanProcessor(rec)))
	otel.SetTextMapPropagator(propagation.TraceContext{})
	t.Cleanup(func() {
		otel.SetTracerProvider(prevTP)
		otel.SetTextMapPropagator(prevProp)
	})
	return rec
}

type ctxPublisher struct{ got context.Context }

func (p *ctxPublisher) Publish(ctx context.Context, _ OutboxEvent) error {
	p.got = ctx
	return nil
}

func TestOutboxContinuesRequestTrace(t *testing.T) {
	rec := withRecorder(t)

	reqCtx, reqSpan := otel.Tracer("teste").Start(context.Background(), "POST /donations")
	carrier := propagation.MapCarrier{}
	otel.GetTextMapPropagator().Inject(reqCtx, carrier)
	reqSpan.End()

	store := &fakeOutbox{pending: []OutboxEvent{{ID: 1, EventType: EventDonationCreated, TraceContext: carrier}}}
	pub := &ctxPublisher{}
	w := NewOutboxWorker(store, pub, slog.New(slog.NewTextHandler(io.Discard, nil)), 0, 10)
	w.ProcessBatch(context.Background())

	got := trace.SpanContextFromContext(pub.got)
	if got.TraceID() != reqSpan.SpanContext().TraceID() {
		t.Fatalf("publicação em outro trace: %s, esperado %s", got.TraceID(), reqSpan.SpanContext().TraceID())
	}
	var producer sdktrace.ReadOnlySpan
	for _, s := range rec.Ended() {
		if s.Name() == "send "+EventDonationCreated {
			producer = s
		}
	}
	if producer == nil || producer.SpanKind() != trace.SpanKindProducer {
		t.Fatalf("span PRODUCER não encontrado: %+v", rec.Ended())
	}
	if producer.Parent().SpanID() != reqSpan.SpanContext().SpanID() {
		t.Errorf("o span de publicação deveria ser filho do span da requisição")
	}
}

func TestSQSMessageCarriesTraceparent(t *testing.T) {
	withRecorder(t)
	ctx, span := otel.Tracer("teste").Start(context.Background(), "send")
	defer span.End()

	client := &fakeSQS{}
	p := &SQSPublisher{client: client, queueURL: "https://sqs/fila"}
	if err := p.Publish(ctx, OutboxEvent{ID: 1, DonationID: 2, EventType: EventDonationCreated, Payload: []byte(`{}`)}); err != nil {
		t.Fatal(err)
	}
	tp := client.in.MessageAttributes["traceparent"].StringValue
	if tp == nil || !strings.Contains(*tp, span.SpanContext().TraceID().String()) {
		t.Errorf("traceparent ausente ou de outro trace: %v", tp)
	}
}

func TestLogsCarryTraceID(t *testing.T) {
	withRecorder(t)
	var buf bytes.Buffer
	log := slog.New(traceHandler{slog.NewJSONHandler(&buf, nil)})
	ctx, span := otel.Tracer("teste").Start(context.Background(), "x")
	log.InfoContext(ctx, "com trace")
	span.End()
	log.Info("sem trace")

	lines := strings.Split(strings.TrimSpace(buf.String()), "\n")
	var first, second map[string]any
	_ = json.Unmarshal([]byte(lines[0]), &first)
	_ = json.Unmarshal([]byte(lines[1]), &second)
	if first["trace_id"] != span.SpanContext().TraceID().String() || first["span_id"] == nil {
		t.Errorf("log sem trace_id/span_id: %v", first)
	}
	if _, ok := second["trace_id"]; ok {
		t.Errorf("log fora de um span não deveria ter trace_id: %v", second)
	}
}

func TestHTTPSpanUsesRoute(t *testing.T) {
	rec := withRecorder(t)
	app := NewApp(newFakeStore(), slog.New(slog.NewTextHandler(io.Discard, nil)))
	h := app.Handler()

	for _, path := range []string{"/donations?limit=5", "/health/ready"} {
		h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest(http.MethodGet, path, nil))
	}
	spans := rec.Ended()
	if len(spans) != 1 {
		t.Fatalf("esperado 1 span (probes ficam de fora), obtido %d", len(spans))
	}
	if spans[0].Name() != "GET /donations" || spans[0].SpanKind() != trace.SpanKindServer {
		t.Errorf("span inesperado: %s (%s)", spans[0].Name(), spans[0].SpanKind())
	}
}

func TestTelemetryDisabledWithoutEndpoint(t *testing.T) {
	t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
	tel, err := setupTelemetry(context.Background())
	if err != nil || tel.logs != nil || len(tel.shutdown) != 0 {
		t.Fatalf("sem endpoint a telemetria deveria ficar desligada: %+v %v", tel, err)
	}
	t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://coletor:4318")
	t.Setenv("OTEL_SDK_DISABLED", "true")
	if telemetryEnabled() {
		t.Error("OTEL_SDK_DISABLED=true deveria desligar a telemetria")
	}
}
