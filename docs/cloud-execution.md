# AWS-to-GCP Cloud Execution

The platform supports two execution approaches.

## Local

- PostgreSQL in Docker
- Moto S3 emulator
- Fake GCS server
- DuckDB warehouse
- Apache Airflow and dbt

The local implementation is used for development
and end-to-end integration testing.

## Cloud

- Amazon RDS PostgreSQL using verified TLS
- Amazon S3 using the AWS credential provider chain
- Google Cloud Storage using Application Default Credentials
- BigQuery external and native tables
- dbt BigQuery transformations

Cloud configuration must be explicitly enabled.
Local emulator endpoints are rejected in cloud mode.

## Loading strategy

1. Extract operational records into Parquet files.
2. Upload objects and verify SHA-256 checksums.
3. Build and verify the ingestion manifest.
4. Create external and native staging tables in BigQuery.
5. Reconcile record counts.
6. Publish the Bronze snapshot in a transaction.
7. Record the manifest in the load-history table.
8. Execute dbt transformations and quality tests.

## Offline dry run

    python scripts/run_cloud_pipeline.py

This command makes no cloud API calls.

## Future cloud execution

Requires pre-provisioned infrastructure, securely injected
environment variables, cloud credentials, and the optional
dbt BigQuery adapter.

Install the adapter in the deployment environment:

    python -m pip install -e ".[bigquery]"

With valid configuration and explicit approval:

    python scripts/run_cloud_pipeline.py --execute --work-dir data/cloud

This operation can incur cloud charges.

## Design limitations

- Live AWS and GCP integration has not been tested.
- Cloud connector API interactions are mocked in CI.
- Checkpoints and accumulated Parquet files require a persistent
  single-writer work directory.
- Snapshot loading assumes compatible source schemas and
  immutable GCS objects.
- Automatic schema evolution and source-delete propagation
  are not implemented.
- Cloud Composer provisioning and remote execution require
  subsequent infrastructure and security phases.
