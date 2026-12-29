"""

"""

# imports
import argparse
import os
import time
from dataclasses import astuple
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from amlmon.ingest.patterns import Attempt, parse_patterns


def dataset_paths(incidence: str, size: str, data_dir: str) -> tuple[Path, Path, Path]:
    """
    """
    this_data = Path(data_dir) / incidence / size
    this_header = f'{incidence}-{size.capitalize()}_'
    accounts_path = this_data / f'{this_header}accounts.csv'
    transactions_path = this_data / f'{this_header}Trans.csv'
    patterns_path = this_data / f'{this_header}Patterns.txt'
    return accounts_path, transactions_path, patterns_path


def get_connection() -> psycopg.Connection:
    """
    """
    load_dotenv()
    return psycopg.connect(
        host=os.environ['DB_HOST'], 
        port=os.environ['DB_PORT'],
        dbname=os.environ['DB_NAME'],
        user=os.environ['DB_USER'],
        password=os.environ['DB_PASSWORD'],
        autocommit=True
    )


def load_accounts(conn: psycopg.Connection, path: Path, dataset: str) -> int:
    """
    """
    with conn.transaction(), conn.cursor() as cur:
        cur.execute('DELETE FROM raw.accounts WHERE dataset = %s', (dataset,))
        cur.execute('''
        CREATE TEMP TABLE tmp_accounts(
        bank_name TEXT, bank_id TEXT, account_number TEXT, entity_id TEXT, entity_name TEXT
        ) ON COMMIT DROP
        ''')
        with open(path, 'rb') as f, cur.copy(
            'COPY tmp_accounts FROM STDIN WITH (FORMAT csv, HEADER true)'
        ) as copy:
            while chunk := f.read(1 << 20):
                copy.write(chunk)
        cur.execute('''
        INSERT INTO raw.accounts
            (bank_name, bank_id, account_number, entity_id, entity_name, dataset)
        SELECT bank_name, bank_id, account_number, entity_id, entity_name, %s
        FROM tmp_accounts
        ''', (dataset,))
        return cur.rowcount


def load_transactions(conn: psycopg.Connection, path: Path, dataset: str) -> int:
    """
    """
    with conn.transaction(), conn.cursor() as cur:
        cur.execute('DELETE FROM raw.transactions WHERE dataset = %s', (dataset,))
        cur.execute('''
        CREATE TEMP TABLE tmp_transactions(
        ts TEXT, from_bank TEXT, from_account TEXT, to_bank TEXT, to_account TEXT,
        amount_received TEXT, receiving_currency TEXT, amount_paid TEXT,
        payment_currency TEXT, payment_format TEXT, is_laundering TEXT
        ) ON COMMIT DROP
        ''')
        with open(path, 'rb') as f, cur.copy(
            'COPY tmp_transactions FROM STDIN WITH (FORMAT csv, HEADER true)'
        ) as copy:
            while chunk := f.read(1 << 20):
                copy.write(chunk)
        cur.execute('''
        INSERT INTO raw.transactions
            (dataset, ts, from_bank, from_account, to_bank, to_account, amount_received,
             receiving_currency, amount_paid, payment_currency, payment_format, is_laundering)
        SELECT %s, ts::timestamp, from_bank, from_account, to_bank, to_account,
               amount_received::numeric, receiving_currency, amount_paid::numeric,
               payment_currency, payment_format, is_laundering::boolean
        FROM tmp_transactions
        ''', (dataset,))
        return cur.rowcount


def load_patterns(conn: psycopg.Connection, attempts: list[Attempt], dataset: str) -> tuple[int, int]:
    with conn.transaction(), conn.cursor() as cur:
        cur.execute('DELETE FROM raw.laundering_attempts WHERE dataset = %s', (dataset,))
        cur.execute('DELETE FROM raw.attempt_transactions WHERE dataset = %s', (dataset,))
        with cur.copy(
            'COPY raw.laundering_attempts (attempt_id, dataset, typology, detail) FROM STDIN'
        ) as copy:
            for attempt in attempts:
                copy.write_row((attempt.attempt_id, dataset, attempt.typology, attempt.detail))
        with cur.copy('''COPY raw.attempt_transactions (
        dataset, attempt_id, ts, from_bank, from_account, to_bank, to_account, amount_received,
        receiving_currency, amount_paid, payment_currency, payment_format, is_laundering)
        FROM STDIN
        ''') as copy:
            n_transactions = 0
            for attempt in attempts:
                for txn in attempt.transactions:
                    copy.write_row((dataset, attempt.attempt_id, *astuple(txn)))
                    n_transactions += 1

    return len(attempts), n_transactions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--incidence', type=str, required=True, choices=['HI', 'LI'], help=' either "HI" or "LI"')
    parser.add_argument('--size', type=str, required=True, choices=['small', 'medium', 'large'], 
                        help='"large", "medium", or "small"'
    )
    parser.add_argument('--data-dir', type=str, default='data/raw', help='relative location of the data.')

    args = parser.parse_args()

    accounts_path, transactions_path, patterns_path = dataset_paths(
        args.incidence, args.size, args.data_dir
    )
    dataset = f'{args.incidence}-{args.size.capitalize()}'

    # parse before touching the DB, so a malformed patterns file fails early
    with open(patterns_path) as f:
        attempts = parse_patterns(f)

    with get_connection() as conn:
        start = time.perf_counter()
        n = load_accounts(conn, accounts_path, dataset)
        print(f'accounts: {n:,} rows in {time.perf_counter() - start:.1f}s')

        start = time.perf_counter()
        n = load_transactions(conn, transactions_path, dataset)
        print(f'transactions: {n:,} rows in {time.perf_counter() - start:.1f}s')

        start = time.perf_counter()
        n_attempts, n_txns = load_patterns(conn, attempts, dataset)
        print(f'patterns: {n_attempts:,} attempts, {n_txns:,} transactions '
              f'in {time.perf_counter() - start:.1f}s')
        with conn.cursor() as cur:
            for table in ('raw.accounts', 'raw.transactions', 'raw.laundering_attempts', 'raw.attempt_transactions'):
                cur.execute(f'ANALYZE {table}')


if __name__ == '__main__':
    main()
