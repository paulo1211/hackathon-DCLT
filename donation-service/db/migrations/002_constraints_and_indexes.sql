ALTER TABLE donations
    ADD CONSTRAINT donations_amount_positive CHECK (amount > 0),
    ADD CONSTRAINT donations_ngo_id_positive CHECK (ngo_id > 0),
    ADD CONSTRAINT donations_status_valid CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED'));

ALTER TABLE donations ALTER COLUMN created_at SET NOT NULL;

CREATE INDEX IF NOT EXISTS idx_donations_ngo_id_id ON donations (ngo_id, id DESC);
