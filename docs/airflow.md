# Airflow Orchestration

## Overview

Apache Airflow 3.3.1 orchestrates the local cross-cloud
ingestion and analytics pipeline.

Airflow runs in a separate Python environment to prevent
dependency conflicts with the ingestion and dbt framework.

## DAG

DAG ID: cross_cloud_local

Tasks:

1. Validate source systems
2. Extract PostgreSQL and S3 data
3. Upload verified Parquet files to GCS
4. Load the Bronze warehouse using the manifest
5. Build reference Silver and Gold models
6. Execute dbt transformations
7. Validate data quality and reconciliation

## Reliability

- Daily schedule at 02:00 UTC
- Two retries per task
- One-minute retry delay
- Fifteen-minute task execution timeout
- Historical catchup disabled
- Maximum one active DAG run
- Manifest propagation through XCom
- Persistent local ingestion checkpoints

## Execution

    make airflow-check
    make airflow-test
    make airflow-ui

The UI is available at http://127.0.0.1:8080.

## Testing

GitHub Actions validates task structure and dependencies
and executes the entire pipeline twice.

The second execution verifies unchanged-input idempotency,
deterministic manifests, and warehouse reconciliation.

Local source validations use fixed synthetic test data.

## Cloud Composer migration

The local DAG demonstrates the orchestration topology.

A managed Cloud Composer deployment requires actual cloud
connectors, remote execution services, BigQuery loading,
externalized checkpoint storage, secret management, and IAM.

The local DAG requires a shared filesystem and a local
DuckDB database. It must not be deployed unchanged to
distributed Composer workers.

Cloud-specific implementation and Terraform provisioning
are planned in subsequent project phases.
