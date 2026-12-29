include .env

export PGHOST := $(DB_HOST)
export PGPORT := $(DB_PORT)
export PGDATABASE := $(DB_NAME)
export PGUSER := $(DB_USER)
export PGPASSWORD := $(DB_PASSWORD)

PSQL := psql -v ON_ERROR_STOP=1
PYTHON := .venv/bin/python
INCIDENCE ?= HI
SIZE ?= small

.PHONY: psql schema indexes load reset-raw rebuild

psql: ## open an interactive psql session
	psql

schema: ## create schemas and raw tables
	$(PSQL) -f sql/00_schemas.sql -f sql/01_raw_tables.sql

indexes: ## create performance indexes
	$(PSQL) -f sql/02_raw_indexes.sql

load: ## load a dataset, e.g. make load SIZE=medium
	$(PYTHON) -m amlmon.ingest.load_raw --incidence $(INCIDENCE) --size $(SIZE)

reset-raw: ## DELETES ALL RAW DATA
	$(PSQL) -c "DROP SCHEMA IF EXISTS raw CASCADE"

rebuild: reset-raw schema load indexes
