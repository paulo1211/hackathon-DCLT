package main

import (
	"context"
	"log/slog"
	"math"
	"strconv"
	"time"
)

type Publisher interface {
	Publish(ctx context.Context, e OutboxEvent) error
}

// OutboxWorker publica no SQS os eventos pendentes do outbox. A entrega é at-least-once,
// então o consumidor precisa deduplicar pelo atributo event_id.
type OutboxWorker struct {
	store     OutboxStore
	publisher Publisher
	log       *slog.Logger

	interval   time.Duration
	batchSize  int
	lease      time.Duration
	publishTTL time.Duration
	baseDelay  time.Duration
	maxDelay   time.Duration
}

func NewOutboxWorker(store OutboxStore, pub Publisher, log *slog.Logger, interval time.Duration, batchSize int) *OutboxWorker {
	return &OutboxWorker{
		store:      store,
		publisher:  pub,
		log:        log,
		interval:   interval,
		batchSize:  batchSize,
		lease:      30 * time.Second,
		publishTTL: 5 * time.Second,
		baseDelay:  time.Second,
		maxDelay:   5 * time.Minute,
	}
}

// O lote usa um contexto sem cancelamento para não ficar pela metade no shutdown.
func (w *OutboxWorker) Run(ctx context.Context) {
	w.log.Info("worker do outbox iniciado", "interval", w.interval.String(), "batch_size", w.batchSize)
	ticker := time.NewTicker(w.interval)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			w.log.Info("worker do outbox finalizado")
			return
		case <-ticker.C:
			// lote cheio: deve ter mais coisa pendente, não espera o próximo tick
			for w.ProcessBatch(context.WithoutCancel(ctx)) == w.batchSize && ctx.Err() == nil {
			}
		}
	}
}

// ProcessBatch devolve quantos eventos foram reservados.
func (w *OutboxWorker) ProcessBatch(ctx context.Context) int {
	events, err := w.store.ClaimOutbox(ctx, w.batchSize, w.lease)
	if err != nil {
		w.log.Error("falha ao reservar eventos do outbox", "error", err)
		return 0
	}
	for _, e := range events {
		pubCtx, cancel := context.WithTimeout(ctx, w.publishTTL)
		err := w.publisher.Publish(pubCtx, e)
		cancel()

		if err != nil {
			delay := w.backoff(e.Attempts + 1)
			w.log.Warn("falha ao publicar evento; nova tentativa agendada",
				"event_id", e.ID, "donation_id", e.DonationID, "attempt", e.Attempts+1,
				"retry_in", delay.String(), "error", err)
			if mErr := w.store.MarkFailed(ctx, e.ID, err.Error(), delay); mErr != nil {
				w.log.Error("falha ao registrar erro do evento", "event_id", e.ID, "error", mErr)
			}
			continue
		}
		if err := w.store.MarkPublished(ctx, e.ID); err != nil {
			// quando o lease expirar, o evento é publicado de novo
			w.log.Error("evento publicado mas não marcado", "event_id", e.ID, "error", err)
			continue
		}
		w.log.Info("evento publicado", "event_id", e.ID, "donation_id", e.DonationID, "event_type", e.EventType)
	}
	return len(events)
}

// 1s, 2s, 4s... até maxDelay
func (w *OutboxWorker) backoff(attempt int) time.Duration {
	d := float64(w.baseDelay) * math.Pow(2, float64(attempt-1))
	if d > float64(w.maxDelay) {
		return w.maxDelay
	}
	return time.Duration(d)
}

// LogPublisher substitui o SQS no ambiente local.
type LogPublisher struct{ log *slog.Logger }

func (p LogPublisher) Publish(_ context.Context, e OutboxEvent) error {
	p.log.Info("SQS não configurado; evento apenas registrado em log",
		"event_id", strconv.FormatInt(e.ID, 10), "event_type", e.EventType, "payload", string(e.Payload))
	return nil
}
