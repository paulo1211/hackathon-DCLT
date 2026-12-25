-- Contexto W3C (traceparent/tracestate) da requisição que criou o evento. O worker usa para a
-- publicação no SQS aparecer no mesmo trace da doação.
ALTER TABLE donation_outbox ADD COLUMN IF NOT EXISTS trace_context JSONB;
