ALTER TABLE donations ADD COLUMN idempotency_key VARCHAR(128);
CREATE UNIQUE INDEX IF NOT EXISTS uq_donations_idempotency_key
    ON donations (idempotency_key) WHERE idempotency_key IS NOT NULL;

-- Outbox: o evento é gravado na mesma transação da doação e publicado no SQS
-- depois, pelo worker. Ver docs/arquitetura/adr/0002-transactional-outbox-sqs.md
CREATE TABLE IF NOT EXISTS donation_outbox (
    id BIGSERIAL PRIMARY KEY,
    donation_id INT NOT NULL REFERENCES donations (id),
    event_type VARCHAR(50) NOT NULL,
    payload JSONB NOT NULL,
    attempts INT NOT NULL DEFAULT 0,
    last_error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    locked_until TIMESTAMPTZ,
    published_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_donation_outbox_pending
    ON donation_outbox (next_attempt_at, id) WHERE published_at IS NULL;
