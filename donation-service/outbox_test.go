package main

import (
	"context"
	"errors"
	"sync"
	"testing"
	"time"

	"github.com/aws/aws-sdk-go-v2/service/sqs"
)

type fakeOutbox struct {
	pending   []OutboxEvent
	published []int64
	failed    map[int64]time.Duration
	claimErr  error
}

func (f *fakeOutbox) ClaimOutbox(_ context.Context, limit int, _ time.Duration) ([]OutboxEvent, error) {
	if f.claimErr != nil {
		return nil, f.claimErr
	}
	n := min(limit, len(f.pending))
	batch := f.pending[:n]
	f.pending = f.pending[n:]
	return batch, nil
}

func (f *fakeOutbox) MarkPublished(_ context.Context, id int64) error {
	f.published = append(f.published, id)
	return nil
}

func (f *fakeOutbox) MarkFailed(_ context.Context, id int64, _ string, d time.Duration) error {
	f.failed[id] = d
	return nil
}

type fakePublisher struct {
	mu      sync.Mutex
	failIDs map[int64]bool
	sent    []int64
}

func (p *fakePublisher) Publish(_ context.Context, e OutboxEvent) error {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.failIDs[e.ID] {
		return errors.New("sqs indisponível")
	}
	p.sent = append(p.sent, e.ID)
	return nil
}

func (p *fakePublisher) count() int {
	p.mu.Lock()
	defer p.mu.Unlock()
	return len(p.sent)
}

func TestOutboxWorkerPublishesAndSchedulesRetry(t *testing.T) {
	store := &fakeOutbox{
		pending: []OutboxEvent{{ID: 1}, {ID: 2, Attempts: 3}, {ID: 3}},
		failed:  map[int64]time.Duration{},
	}
	pub := &fakePublisher{failIDs: map[int64]bool{2: true}}
	w := NewOutboxWorker(store, pub, testLogger(), time.Second, 10)

	if n := w.ProcessBatch(context.Background()); n != 3 {
		t.Fatalf("processou %d, esperado 3", n)
	}
	if len(store.published) != 2 || store.published[0] != 1 || store.published[1] != 3 {
		t.Errorf("publicados = %v, esperado [1 3]", store.published)
	}
	// quarta tentativa: 8s
	if d, ok := store.failed[2]; !ok || d != 8*time.Second {
		t.Errorf("evento 2 deveria ser reagendado em 8s, veio %v (ok=%v)", d, ok)
	}
}

func TestOutboxWorkerClaimError(t *testing.T) {
	store := &fakeOutbox{claimErr: errors.New("db down"), failed: map[int64]time.Duration{}}
	w := NewOutboxWorker(store, &fakePublisher{}, testLogger(), time.Second, 10)
	if n := w.ProcessBatch(context.Background()); n != 0 {
		t.Errorf("processou %d, esperado 0", n)
	}
}

func TestOutboxBackoffIsCapped(t *testing.T) {
	w := NewOutboxWorker(nil, nil, testLogger(), time.Second, 1)
	if got := w.backoff(1); got != time.Second {
		t.Errorf("backoff(1) = %v", got)
	}
	if got := w.backoff(50); got != 5*time.Minute {
		t.Errorf("backoff(50) = %v, esperado teto de 5m", got)
	}
}

func TestOutboxWorkerRunStopsOnCancel(t *testing.T) {
	store := &fakeOutbox{pending: []OutboxEvent{{ID: 1}}, failed: map[int64]time.Duration{}}
	pub := &fakePublisher{}
	w := NewOutboxWorker(store, pub, testLogger(), 10*time.Millisecond, 10)

	ctx, cancel := context.WithCancel(context.Background())
	done := make(chan struct{})
	go func() { w.Run(ctx); close(done) }()

	deadline := time.After(2 * time.Second)
	for pub.count() == 0 {
		select {
		case <-deadline:
			t.Fatal("evento não publicado a tempo")
		case <-time.After(5 * time.Millisecond):
		}
	}
	cancel()
	select {
	case <-done:
	case <-time.After(2 * time.Second):
		t.Fatal("worker não parou após cancelamento")
	}
}

type fakeSQS struct{ in *sqs.SendMessageInput }

func (f *fakeSQS) SendMessage(_ context.Context, in *sqs.SendMessageInput, _ ...func(*sqs.Options)) (*sqs.SendMessageOutput, error) {
	f.in = in
	return &sqs.SendMessageOutput{}, nil
}

func TestSQSPublisherMessage(t *testing.T) {
	client := &fakeSQS{}
	p := &SQSPublisher{client: client, queueURL: "https://sqs/fila"}
	err := p.Publish(context.Background(), OutboxEvent{ID: 7, DonationID: 42, EventType: EventDonationCreated, Payload: []byte(`{"id":42}`)})
	if err != nil {
		t.Fatal(err)
	}
	if *client.in.QueueUrl != "https://sqs/fila" || *client.in.MessageBody != `{"id":42}` {
		t.Errorf("mensagem inesperada: %+v", client.in)
	}
	if v := client.in.MessageAttributes["event_id"].StringValue; v == nil || *v != "7" {
		t.Errorf("atributo event_id ausente/errado")
	}
}
