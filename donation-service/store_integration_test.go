package main

// Testes contra um PostgreSQL de verdade. Só rodam com TEST_DATABASE_URL definida:
//
//	TEST_DATABASE_URL=postgres://postgres:postgres@localhost:5432/donation_test?sslmode=disable go test ./...

import (
	"context"
	"database/sql"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"go.opentelemetry.io/otel"
)

func integrationDB(t *testing.T) *sql.DB {
	t.Helper()
	url := os.Getenv("TEST_DATABASE_URL")
	if url == "" {
		t.Skip("TEST_DATABASE_URL não definida; pulando teste de integração")
	}
	ctx := context.Background()
	cfg := Config{DatabaseURL: url, DBMaxOpenConns: 10, DBMaxIdleConns: 2, DBConnMaxLifetime: time.Minute, DBConnectTimeout: 10 * time.Second}
	db, err := openDB(ctx, cfg, testLogger())
	if err != nil {
		t.Fatal(err)
	}
	if _, err := db.Exec(`DROP TABLE IF EXISTS donation_outbox, donations, schema_migrations`); err != nil {
		t.Fatal(err)
	}
	if err := RunMigrations(ctx, db, testLogger()); err != nil {
		t.Fatal(err)
	}
	// a segunda execução não pode falhar nem reaplicar nada
	if err := RunMigrations(ctx, db, testLogger()); err != nil {
		t.Fatalf("segunda execução das migrações falhou: %v", err)
	}
	t.Cleanup(func() { db.Close() })
	return db
}

func TestIntegrationCreateAndList(t *testing.T) {
	db := integrationDB(t)
	s := NewPostgresStore(db)
	ctx := context.Background()

	for i := 1; i <= 3; i++ {
		d, created, err := s.CreateDonation(ctx, DonationInput{NgoID: i, Amount: 10.5, DonorName: "Ana"}, StatusApproved, "")
		if err != nil || !created || d.ID == 0 || d.CreatedAt.IsZero() {
			t.Fatalf("create: d=%+v created=%v err=%v", d, created, err)
		}
	}

	page, err := s.ListDonations(ctx, 2, 0)
	if err != nil || len(page) != 2 || page[0].ID != 3 || page[0].Amount != 10.5 {
		t.Fatalf("list: %+v err=%v", page, err)
	}
	page, err = s.ListDonations(ctx, 10, page[1].ID)
	if err != nil || len(page) != 1 || page[0].ID != 1 {
		t.Fatalf("list página 2: %+v err=%v", page, err)
	}

	var outbox int
	_ = db.QueryRow(`SELECT count(*) FROM donation_outbox`).Scan(&outbox)
	if outbox != 3 {
		t.Errorf("%d eventos no outbox, esperado 3 (um por doação)", outbox)
	}
}

func TestIntegrationConstraintsRejectInvalidData(t *testing.T) {
	db := integrationDB(t)
	_, err := db.Exec(`INSERT INTO donations (ngo_id, amount, donor_name, status) VALUES (1, -5, 'x', 'APPROVED')`)
	if err == nil {
		t.Error("o banco deveria rejeitar amount negativo")
	}
}

func TestIntegrationIdempotencyUnderConcurrency(t *testing.T) {
	db := integrationDB(t)
	s := NewPostgresStore(db)
	ctx := context.Background()
	in := DonationInput{NgoID: 1, Amount: 25, DonorName: "Bia"}

	const n = 10
	var wg sync.WaitGroup
	var mu sync.Mutex
	created, ids := 0, map[int]bool{}
	for i := 0; i < n; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			d, c, err := s.CreateDonation(ctx, in, StatusApproved, "chave-concorrente")
			if err != nil {
				t.Error(err)
				return
			}
			mu.Lock()
			defer mu.Unlock()
			ids[d.ID] = true
			if c {
				created++
			}
		}()
	}
	wg.Wait()

	if created != 1 || len(ids) != 1 {
		t.Errorf("created=%d ids=%v: esperado exatamente 1 doação", created, ids)
	}
	var outbox int
	_ = db.QueryRow(`SELECT count(*) FROM donation_outbox`).Scan(&outbox)
	if outbox != 1 {
		t.Errorf("%d eventos no outbox, esperado 1", outbox)
	}
}

func TestIntegrationOutboxClaimAndRetry(t *testing.T) {
	db := integrationDB(t)
	s := NewPostgresStore(db)
	ctx := context.Background()
	for i := 0; i < 3; i++ {
		if _, _, err := s.CreateDonation(ctx, DonationInput{NgoID: 1, Amount: 1, DonorName: "C"}, StatusApproved, ""); err != nil {
			t.Fatal(err)
		}
	}

	first, err := s.ClaimOutbox(ctx, 2, time.Minute)
	if err != nil || len(first) != 2 {
		t.Fatalf("claim 1: %d eventos err=%v", len(first), err)
	}
	// os dois primeiros estão reservados, então sobra um
	second, _ := s.ClaimOutbox(ctx, 10, time.Minute)
	if len(second) != 1 {
		t.Fatalf("claim 2: %d eventos, esperado 1 (os outros estão reservados)", len(second))
	}

	if err := s.MarkPublished(ctx, first[0].ID); err != nil {
		t.Fatal(err)
	}
	if err := s.MarkFailed(ctx, first[1].ID, "timeout", 0); err != nil {
		t.Fatal(err)
	}
	again, _ := s.ClaimOutbox(ctx, 10, time.Minute)
	if len(again) != 1 || again[0].ID != first[1].ID || again[0].Attempts != 1 {
		t.Fatalf("após falha: %+v", again)
	}
}

func TestIntegrationWorkerEndToEnd(t *testing.T) {
	db := integrationDB(t)
	s := NewPostgresStore(db)
	ctx := context.Background()
	if _, _, err := s.CreateDonation(ctx, DonationInput{NgoID: 1, Amount: 1, DonorName: "D"}, StatusApproved, ""); err != nil {
		t.Fatal(err)
	}

	// SQS fora
	down := &fakePublisher{failIDs: map[int64]bool{1: true}}
	NewOutboxWorker(s, down, testLogger(), time.Second, 10).ProcessBatch(ctx)
	var pending int
	var lastErr sql.NullString
	_ = db.QueryRow(`SELECT count(*), max(last_error) FROM donation_outbox WHERE published_at IS NULL`).Scan(&pending, &lastErr)
	if pending != 1 || !lastErr.Valid {
		t.Fatalf("pending=%d last_error=%v: evento deveria seguir pendente", pending, lastErr)
	}

	// SQS volta
	_, _ = db.Exec(`UPDATE donation_outbox SET next_attempt_at = now()`)
	up := &fakePublisher{}
	NewOutboxWorker(s, up, testLogger(), time.Second, 10).ProcessBatch(ctx)
	_ = db.QueryRow(`SELECT count(*) FROM donation_outbox WHERE published_at IS NULL`).Scan(&pending)
	if pending != 0 || up.count() != 1 {
		t.Errorf("pending=%d enviados=%d: evento deveria ter sido publicado", pending, up.count())
	}
}

func TestIntegrationOutboxKeepsTraceContext(t *testing.T) {
	withRecorder(t)
	db := integrationDB(t)
	s := NewPostgresStore(db)
	ctx, span := otel.Tracer("teste").Start(context.Background(), "POST /donations")
	if _, _, err := s.CreateDonation(ctx, DonationInput{NgoID: 1, Amount: 5, DonorName: "T"}, StatusApproved, ""); err != nil {
		t.Fatal(err)
	}
	span.End()
	// doação criada fora de um trace: o evento segue sem contexto
	if _, _, err := s.CreateDonation(context.Background(), DonationInput{NgoID: 1, Amount: 6, DonorName: "U"}, StatusApproved, ""); err != nil {
		t.Fatal(err)
	}

	if n, err := s.PendingOutbox(context.Background()); err != nil || n != 2 {
		t.Fatalf("pendentes: %d err=%v", n, err)
	}
	events, err := s.ClaimOutbox(context.Background(), 10, time.Minute)
	if err != nil || len(events) != 2 {
		t.Fatalf("claim: %d eventos err=%v", len(events), err)
	}
	if tp := events[0].TraceContext.Get("traceparent"); !strings.Contains(tp, span.SpanContext().TraceID().String()) {
		t.Errorf("traceparent não foi guardado no outbox: %q", tp)
	}
	if events[1].TraceContext != nil {
		t.Errorf("evento sem trace não deveria ter contexto: %v", events[1].TraceContext)
	}
}
