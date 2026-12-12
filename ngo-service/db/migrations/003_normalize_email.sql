UPDATE ngos SET email = lower(email) WHERE email <> lower(email);
ALTER TABLE ngos ADD CONSTRAINT ngos_email_lowercase CHECK (email = lower(email));
ALTER TABLE ngos ALTER COLUMN created_at SET NOT NULL;
