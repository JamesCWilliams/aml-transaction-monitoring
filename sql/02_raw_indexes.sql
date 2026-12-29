CREATE INDEX IF NOT EXISTS brin_transactions_ts ON raw.transactions USING brin (ts);

CREATE INDEX IF NOT EXISTS ix_attempt_transactions_dataset_attempt 
    ON raw.attempt_transactions (dataset, attempt_id);
