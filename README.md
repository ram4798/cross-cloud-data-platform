# Cross-Cloud Data Platform | AWS to GCP

An end-to-end data engineering portfolio project designed to
ingest operational data from AWS PostgreSQL and S3 into a
GCP analytical warehouse using Python, Cloud Storage,
BigQuery, Airflow, dbt, Terraform, and GitHub Actions.

The project includes a fully executable local data pipeline,
cloud integration implementations, infrastructure definitions,
automated tests, and release automation.

> Deployment status: The local pipeline is operational and
> tested. AWS and GCP integrations are validated using emulators
> and mocked clients. Live cloud resources have not been
> provisioned.

## Architecture

~~~mermaid
flowchart TD
    subgraph AWS["AWS Source Layer"]
        PG["PostgreSQL / RDS"]
        S3["Amazon S3"]
    end

    subgraph Ingestion["Python Ingestion"]
        EX["Batch Extraction"]
        ST["Checkpoints and Retry Management"]
        PQ["Parquet and SHA-256 Validation"]
        MF["Manifest Tracking"]
    end

    subgraph GCP["GCP Analytical Platform"]
        CS["Google Cloud Storage"]
        BQ["BigQuery Bronze"]
        DBT["dbt Transformations"]
        MART["Analytical Facts and Dimensions"]
    end

    AF["Airflow / Cloud Composer"]
    TF["Terraform"]
    IAM["IAM and Identity Federation"]
    CI["GitHub Actions CI/CD"]

    PG --> EX
    S3 --> EX
    EX --> ST
    ST --> PQ
    PQ --> MF
    MF --> CS
    CS --> BQ
    BQ --> DBT
    DBT --> MART

    AF -.-> EX
    AF -.-> DBT
    IAM -.-> EX
    IAM -.-> CS
    TF -.-> AWS
    TF -.-> GCP
    CI -.-> TF
    CI -.-> AF
~~~

## Technology stack

| Component | Cloud architecture | Local implementation |
|---|---|---|
| Transactional source | Amazon RDS PostgreSQL | PostgreSQL 16 |
| Object storage source | Amazon S3 | Moto S3 emulator |
| Ingestion | Python, boto3, psycopg | Python 3.11 |
| Storage format | Parquet | PyArrow |
| Landing storage | Google Cloud Storage | Fake GCS Server |
| Analytical warehouse | BigQuery | DuckDB |
| Transformations | dbt BigQuery | dbt Core and DuckDB |
| Orchestration | Cloud Composer | Apache Airflow |
| Security | IAM, STS, Secret Manager | Mocked SDK tests |
| Infrastructure | Terraform | Mock provider tests |
| CI/CD | GitHub Actions | Automated validation and release packaging |

## Key features

- Batched extraction from relational and object storage sources.
- Incremental PostgreSQL watermarks and ingestion checkpoints.
- Retry handling and structured logging.
- Parquet serialization with SHA-256 integrity checks.
- Deterministic ingestion manifests.
- Duplicate-file detection and repeatability validation.
- Bronze, Silver, and Gold warehouse transformations.
- dbt staging, intermediate, and analytical models.
- Airflow orchestration with retries and quality gates.
- AWS and GCP infrastructure definitions.
- Scoped cloud identities and temporary credential exchange.
- Versioned deployment artifacts with checksum verification.

## Validated results

The local platform was tested with a reproducible synthetic
e-commerce dataset.

| Metric | Result |
|---|---:|
| Customers | 1,000 |
| Products | 200 |
| Orders | 5,000 |
| Order items | 15,000 |
| Payments | 5,000 |
| Customer activity events | 20,000 |
| Total records | 46,200 |
| Parquet files | 57 |
| dbt models | 16 |
| dbt data quality tests | 49 |
| Python unit tests | 116 |
| AWS Terraform tests | 6 |
| GCP Terraform tests | 10 |

The ingestion validation confirmed that an unchanged repeat
execution uploaded zero additional files and skipped all
57 previously ingested objects.

The warehouse reconciliation and repeated Airflow executions
also completed successfully.

## Local quick start

### Requirements

- Python 3.11
- Docker Desktop and Docker Compose
- Git
- Make
- Terraform 1.7 or newer for infrastructure tests

### Setup

~~~bash
git clone https://github.com/Vikas20254/cross-cloud-data-platform.git

cd cross-cloud-data-platform

python3.11 -m venv .venv

source .venv/bin/activate

python -m pip install -e ".[dev]"

test -f .env || cp .env.example .env

docker compose up -d --wait

make smoke
~~~

Initialize the synthetic data sources using the instructions in:

- [Source database](docs/source-database.md)
- [S3 source](docs/s3-source.md)
- [Local development](docs/local-development.md)

### Run local validation

~~~bash
make validate-sources

make check-gcs

make check-warehouse

ruff check .

python -m pytest -q
~~~

See the warehouse and dbt documentation for loading the
persistent local warehouse and running analytics directly.

### Airflow setup

~~~bash
python3.11 -m venv .venv-airflow

.venv-airflow/bin/python -m pip install \
  -r orchestration/requirements.txt \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.3.1/constraints-3.11.txt"

export AIRFLOW_HOME="$PWD/.airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/orchestration/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False

.venv-airflow/bin/airflow db migrate

make airflow-check

make airflow-test
~~~

Start the local Airflow interface:

~~~bash
make airflow-ui
~~~

Open http://localhost:8080.

### Terraform validation

~~~bash
terraform -chdir=terraform/aws init -backend=false

terraform -chdir=terraform/aws validate

terraform -chdir=terraform/aws test

terraform -chdir=terraform/gcp init -backend=false

terraform -chdir=terraform/gcp validate

terraform -chdir=terraform/gcp test
~~~

All infrastructure tests use mocked providers and require
no cloud credentials.

### Cloud execution dry run

~~~bash
python scripts/run_cloud_pipeline.py

python scripts/run_federated_pipeline.py
~~~

These commands do not call cloud services.

## CI/CD

GitHub Actions provides three workflows:

1. Continuous Integration: Python quality checks, source
   integration, ingestion, warehouse, dbt, and Airflow tests.
2. Terraform Infrastructure CI: formatting, validation,
   and mocked infrastructure tests.
3. Cloud Deployment: versioned Composer release packages,
   checksum verification, and gated optional cloud deployment.

Actual cloud deployment remains disabled by default.

## Repository structure

~~~text
cross-cloud-data-platform/
├── .github/workflows/
├── dbt/
├── docs/
├── orchestration/
│   ├── dags/
│   └── composer/
├── scripts/
├── sql/
├── src/cross_cloud/
│   ├── extractors/
│   ├── generators/
│   ├── quality/
│   ├── state/
│   ├── storage/
│   └── warehouse/
├── terraform/
│   ├── aws/
│   └── gcp/
├── tests/
├── docker-compose.yml
├── Makefile
└── pyproject.toml
~~~

## Documentation

- [Architecture and design](docs/architecture.md)
- [Validated project results](docs/verification.md)
- [Local development](docs/local-development.md)
- [Synthetic data generation](docs/synthetic-data.md)
- [Source database](docs/source-database.md)
- [S3 source](docs/s3-source.md)
- [Source data quality](docs/source-quality.md)
- [Ingestion framework](docs/ingestion-framework.md)
- [Cross-cloud ingestion](docs/cross-cloud-ingestion.md)
- [Warehouse architecture](docs/warehouse.md)
- [dbt transformations](docs/dbt.md)
- [Airflow orchestration](docs/airflow.md)
- [Cloud execution](docs/cloud-execution.md)
- [Terraform infrastructure](docs/terraform.md)
- [IAM security](docs/iam-security.md)
- [Cloud Composer](docs/composer.md)
- [Deployment automation](docs/deployment.md)

## Deployment boundaries

Live deployment requires AWS and GCP accounts, billing approval,
private cross-cloud connectivity, a read-only PostgreSQL user,
a secured remote Terraform state backend, valid cloud identities,
and compatible Composer dependencies.

The managed Composer DAG currently uses full snapshot execution.
Persistent incremental checkpoints across managed workers are
future work.

Actual cloud authentication, BigQuery execution, and Composer
deployment have not been independently verified against live
cloud services.

This project is designed for learning, reproducible development,
and demonstration of cross-cloud data engineering patterns.
