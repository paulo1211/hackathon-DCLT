package main

import (
	"context"

	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/metric"
)

// Métricas de negócio. Com o provider no-op (telemetria desligada) os instrumentos não fazem nada.
type businessMetrics struct {
	donationsCreated metric.Int64Counter
	donationsAmount  metric.Float64Counter
	outboxPublished  metric.Int64Counter
	outboxFailures   metric.Int64Counter
}

func newBusinessMetrics() businessMetrics {
	m := otel.Meter(serviceName)
	var bm businessMetrics
	bm.donationsCreated, _ = m.Int64Counter("donations.created",
		metric.WithDescription("Doações registradas"), metric.WithUnit("{donation}"))
	bm.donationsAmount, _ = m.Float64Counter("donations.amount",
		metric.WithDescription("Valor total doado"), metric.WithUnit("{BRL}"))
	bm.outboxPublished, _ = m.Int64Counter("outbox.published",
		metric.WithDescription("Eventos publicados no SQS"), metric.WithUnit("{event}"))
	bm.outboxFailures, _ = m.Int64Counter("outbox.publish.failures",
		metric.WithDescription("Falhas ao publicar eventos no SQS"), metric.WithUnit("{event}"))
	return bm
}

// registerOutboxGauge mede os eventos ainda não publicados a cada coleta. Se o número só cresce,
// o SQS ou o worker estão com problema.
func registerOutboxGauge(store *PostgresStore) error {
	_, err := otel.Meter(serviceName).Int64ObservableGauge("outbox.pending",
		metric.WithDescription("Eventos do outbox aguardando publicação"), metric.WithUnit("{event}"),
		metric.WithInt64Callback(func(ctx context.Context, o metric.Int64Observer) error {
			n, err := store.PendingOutbox(ctx)
			if err != nil {
				return err
			}
			o.Observe(n)
			return nil
		}))
	return err
}
