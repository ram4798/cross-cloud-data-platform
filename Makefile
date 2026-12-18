.PHONY: help setup up down status logs test lint check

help:
	@echo "setup  - Install Python dependencies"
	@echo "up     - Start local infrastructure"
	@echo "down   - Stop local infrastructure"
	@echo "status - Check container status"
	@echo "logs   - View infrastructure logs"
	@echo "test   - Run unit tests"
	@echo "lint   - Run code quality checks"
	@echo "check  - Run all code checks"

setup:
	python -m pip install -e ".[dev]"

up:
	docker compose up -d

down:
	docker compose down

status:
	docker compose ps

logs:
	docker compose logs --tail=100

test:
	python -m pytest -v

lint:
	ruff check .

check: lint test

.PHONY: smoke
smoke:
	python scripts/check_infrastructure.py

.PHONY: init-db
init-db:
	bash scripts/init_database.sh

.PHONY: seed-db
seed-db:
	python scripts/seed_postgres.py

.PHONY: seed-s3
seed-s3:
	python scripts/seed_s3.py

.PHONY: validate-sources seed-all
validate-sources:
	python scripts/validate_sources.py

seed-all:
	$(MAKE) init-db
	$(MAKE) seed-db
	$(MAKE) seed-s3
	$(MAKE) validate-sources

.PHONY: ingest check-ingestion
ingest:
	python scripts/run_ingestion.py

check-ingestion:
	python scripts/check_ingestion.py

.PHONY: upload-gcs check-gcs
upload-gcs:
	python scripts/upload_gcs.py

check-gcs:
	python scripts/check_gcs_ingestion.py

.PHONY: warehouse check-warehouse
warehouse:
	python scripts/transform_warehouse.py

check-warehouse:
	python scripts/check_warehouse_integration.py

WAREHOUSE_PATH ?= $(CURDIR)/data/warehouse/ecommerce.duckdb

.PHONY: dbt-profile dbt-build dbt-docs check-dbt

dbt-profile:
	@test -f dbt/profiles.yml || cp dbt/profiles.example.yml dbt/profiles.yml

dbt-build: dbt-profile
	WAREHOUSE_PATH="$(WAREHOUSE_PATH)" dbt build --project-dir dbt --profiles-dir dbt

dbt-docs: dbt-profile
	WAREHOUSE_PATH="$(WAREHOUSE_PATH)" dbt docs generate --project-dir dbt --profiles-dir dbt

check-dbt: dbt-build
	python scripts/check_dbt.py --database "$(WAREHOUSE_PATH)"

.PHONY: airflow-check airflow-test airflow-ui

airflow-check:
	.venv-airflow/bin/python orchestration/check_dag.py

airflow-test:
	python orchestration/check_pipeline.py

airflow-ui:
	AIRFLOW_HOME="$(CURDIR)/.airflow" \
	AIRFLOW__CORE__DAGS_FOLDER="$(CURDIR)/orchestration/dags" \
	AIRFLOW__CORE__LOAD_EXAMPLES=False \
	AIRFLOW__API__HOST=127.0.0.1 \
	AIRFLOW__API__PORT=8080 \
	CROSS_CLOUD_PROJECT_ROOT="$(CURDIR)" \
	PATH="$(CURDIR)/.venv-airflow/bin:$$PATH" .venv-airflow/bin/airflow standalone
