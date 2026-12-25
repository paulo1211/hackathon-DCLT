package main

import (
	"context"
	"database/sql"
	"encoding/json"
	"errors"
	"fmt"
	"time"

	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/propagation"
)

// Store é uma interface para os testes dos handlers e do worker rodarem sem banco.
type Store interface {
	Ping(ctx context.Context) error
	// Se a idempotencyKey já foi usada, devolve a doação existente com created=false.
	CreateDonation(ctx context.Context, in DonationInput, status, idempotencyKey string) (d Donation, created bool, err error)
	ListDonations(ctx context.Context, limit, beforeID int) ([]Donation, error)
	OutboxStore
}

type OutboxStore interface {
	// SKIP LOCKED + lease: duas réplicas nunca pegam o mesmo evento.
	ClaimOutbox(ctx context.Context, limit int, leaseFor time.Duration) ([]OutboxEvent, error)
	MarkPublished(ctx context.Context, id int64) error
	MarkFailed(ctx context.Context, id int64, errMsg string, retryAfter time.Duration) error
}

type OutboxEvent struct {
	ID         int64
	DonationID int
	EventType  string
	Payload    []byte
	Attempts   int
	// traceparent e tracestate da requisição que criou a doação
	TraceContext propagation.MapCarrier
}

type PostgresStore struct {
	db *sql.DB
}

func NewPostgresStore(db *sql.DB) *PostgresStore { return &PostgresStore{db: db} }

func (s *PostgresStore) Ping(ctx context.Context) error { return s.db.PingContext(ctx) }

func (s *PostgresStore) CreateDonation(ctx context.Context, in DonationInput, status, idempotencyKey string) (Donation, bool, error) {
	tx, err := s.db.BeginTx(ctx, nil)
	if err != nil {
		return Donation{}, false, fmt.Errorf("iniciar transação: %w", err)
	}
	defer tx.Rollback() //nolint:errcheck // no-op após Commit

	d := Donation{NgoID: in.NgoID, Amount: in.Amount, DonorName: in.DonorName, Status: status}
	var key sql.NullString
	if idempotencyKey != "" {
		key = sql.NullString{String: idempotencyKey, Valid: true}
	}

	err = tx.QueryRowContext(ctx, `
		INSERT INTO donations (ngo_id, amount, donor_name, status, idempotency_key)
		VALUES ($1, $2, $3, $4, $5)
		ON CONFLICT (idempotency_key) WHERE idempotency_key IS NOT NULL DO NOTHING
		RETURNING id, created_at`,
		d.NgoID, d.Amount, d.DonorName, d.Status, key,
	).Scan(&d.ID, &d.CreatedAt)

	if errors.Is(err, sql.ErrNoRows) {
		// chave repetida: devolve a doação original e não gera evento
		existing, err := s.donationByKey(ctx, tx, idempotencyKey)
		if err != nil {
			return Donation{}, false, err
		}
		return existing, false, tx.Commit()
	}
	if err != nil {
		return Donation{}, false, fmt.Errorf("inserir doação: %w", err)
	}

	payload, err := json.Marshal(d)
	if err != nil {
		return Donation{}, false, fmt.Errorf("serializar evento: %w", err)
	}
	// guarda o contexto do trace para a publicação, que acontece depois no worker, continuar o
	// mesmo trace da requisição
	carrier := propagation.MapCarrier{}
	otel.GetTextMapPropagator().Inject(ctx, carrier)
	var traceCtx []byte
	if len(carrier) > 0 {
		if traceCtx, err = json.Marshal(carrier); err != nil {
			return Donation{}, false, fmt.Errorf("serializar contexto do trace: %w", err)
		}
	}
	if _, err := tx.ExecContext(ctx,
		`INSERT INTO donation_outbox (donation_id, event_type, payload, trace_context) VALUES ($1, $2, $3, $4)`,
		d.ID, EventDonationCreated, payload, traceCtx,
	); err != nil {
		return Donation{}, false, fmt.Errorf("inserir evento no outbox: %w", err)
	}

	if err := tx.Commit(); err != nil {
		return Donation{}, false, fmt.Errorf("commit: %w", err)
	}
	return d, true, nil
}

func (s *PostgresStore) donationByKey(ctx context.Context, tx *sql.Tx, key string) (Donation, error) {
	var d Donation
	err := tx.QueryRowContext(ctx, `
		SELECT id, ngo_id, amount, donor_name, status, created_at
		FROM donations WHERE idempotency_key = $1`, key,
	).Scan(&d.ID, &d.NgoID, &d.Amount, &d.DonorName, &d.Status, &d.CreatedAt)
	if err != nil {
		return Donation{}, fmt.Errorf("buscar doação pela idempotency key: %w", err)
	}
	return d, nil
}

func (s *PostgresStore) ListDonations(ctx context.Context, limit, beforeID int) ([]Donation, error) {
	query := `SELECT id, ngo_id, amount, donor_name, status, created_at FROM donations`
	args := []any{limit}
	if beforeID > 0 {
		query += ` WHERE id < $2`
		args = append(args, beforeID)
	}
	query += ` ORDER BY id DESC LIMIT $1`

	rows, err := s.db.QueryContext(ctx, query, args...)
	if err != nil {
		return nil, fmt.Errorf("listar doações: %w", err)
	}
	defer rows.Close()

	donations := make([]Donation, 0, limit)
	for rows.Next() {
		var d Donation
		if err := rows.Scan(&d.ID, &d.NgoID, &d.Amount, &d.DonorName, &d.Status, &d.CreatedAt); err != nil {
			return nil, fmt.Errorf("ler doação: %w", err)
		}
		donations = append(donations, d)
	}
	if err := rows.Err(); err != nil {
		return nil, fmt.Errorf("iterar doações: %w", err)
	}
	return donations, nil
}

func (s *PostgresStore) ClaimOutbox(ctx context.Context, limit int, leaseFor time.Duration) ([]OutboxEvent, error) {
	rows, err := s.db.QueryContext(ctx, `
		UPDATE donation_outbox SET locked_until = now() + make_interval(secs => $2)
		WHERE id IN (
			SELECT id FROM donation_outbox
			WHERE published_at IS NULL
			  AND next_attempt_at <= now()
			  AND (locked_until IS NULL OR locked_until < now())
			ORDER BY id
			LIMIT $1
			FOR UPDATE SKIP LOCKED
		)
		RETURNING id, donation_id, event_type, payload, attempts, trace_context`,
		limit, leaseFor.Seconds(),
	)
	if err != nil {
		return nil, fmt.Errorf("reservar eventos do outbox: %w", err)
	}
	defer rows.Close()

	var events []OutboxEvent
	for rows.Next() {
		var e OutboxEvent
		var traceCtx []byte
		if err := rows.Scan(&e.ID, &e.DonationID, &e.EventType, &e.Payload, &e.Attempts, &traceCtx); err != nil {
			return nil, fmt.Errorf("ler evento do outbox: %w", err)
		}
		if len(traceCtx) > 0 {
			// contexto ilegível só perde a ligação com o trace; o evento segue normalmente
			_ = json.Unmarshal(traceCtx, &e.TraceContext)
		}
		events = append(events, e)
	}
	return events, rows.Err()
}

func (s *PostgresStore) MarkPublished(ctx context.Context, id int64) error {
	_, err := s.db.ExecContext(ctx,
		`UPDATE donation_outbox SET published_at = now(), locked_until = NULL, last_error = NULL WHERE id = $1`, id)
	return err
}

func (s *PostgresStore) MarkFailed(ctx context.Context, id int64, errMsg string, retryAfter time.Duration) error {
	_, err := s.db.ExecContext(ctx, `
		UPDATE donation_outbox
		SET attempts = attempts + 1,
		    last_error = $2,
		    next_attempt_at = now() + make_interval(secs => $3),
		    locked_until = NULL
		WHERE id = $1`, id, truncate(errMsg, 1000), retryAfter.Seconds())
	return err
}

func (s *PostgresStore) PendingOutbox(ctx context.Context) (int64, error) {
	var n int64
	err := s.db.QueryRowContext(ctx, `SELECT count(*) FROM donation_outbox WHERE published_at IS NULL`).Scan(&n)
	return n, err
}

func truncate(s string, n int) string {
	if len(s) <= n {
		return s
	}
	return s[:n]
}
