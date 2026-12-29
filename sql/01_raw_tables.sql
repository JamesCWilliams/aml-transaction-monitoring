CREATE TABLE IF NOT EXISTS raw.transactions (
    transaction_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dataset TEXT NOT NULL,
    ts TIMESTAMP NOT NULL,
    from_bank TEXT NOT NULL,
    from_account TEXT NOT NULL,
    to_bank TEXT NOT NULL,
    to_account TEXT NOT NULL,
    amount_received NUMERIC NOT NULL,
    receiving_currency TEXT NOT NULL,
    amount_paid NUMERIC NOT NULL,
    payment_currency TEXT NOT NULL,
    payment_format TEXT NOT NULL,
    is_laundering BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS raw.accounts (
    bank_name      TEXT NOT NULL,
    bank_id        TEXT NOT NULL,
    account_number TEXT NOT NULL,
    entity_id      TEXT NOT NULL,
    entity_name    TEXT NOT NULL,
    dataset        TEXT NOT NULL,
    PRIMARY KEY (dataset, bank_id, account_number)
);

CREATE TABLE IF NOT EXISTS raw.laundering_attempts (
    attempt_id INTEGER NOT NULL,
    dataset    TEXT NOT NULL,
    typology   TEXT NOT NULL,
    detail     TEXT,
    PRIMARY KEY (dataset, attempt_id)
);

CREATE TABLE IF NOT EXISTS raw.attempt_transactions (
    dataset TEXT NOT NULL,
    attempt_id INTEGER NOT NULL,
    ts TIMESTAMP NOT NULL,
    from_bank TEXT NOT NULL,
    from_account TEXT NOT NULL,
    to_bank TEXT NOT NULL,
    to_account TEXT NOT NULL,
    amount_received NUMERIC NOT NULL,
    receiving_currency TEXT NOT NULL,
    amount_paid NUMERIC NOT NULL,
    payment_currency TEXT NOT NULL,
    payment_format TEXT NOT NULL,
    is_laundering BOOLEAN NOT NULL
);
