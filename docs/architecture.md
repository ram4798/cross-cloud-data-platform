# Architecture and Design Decisions

## Objective

Build a cross-cloud data ingestion platform that extracts
operational information from PostgreSQL and S3 and delivers
analytical data to a BigQuery-oriented warehouse.

## Data flow

1. Extract operational records in batches.
2. Track PostgreSQL watermarks and file ingestion status.
3. Serialize records into Parquet files.
4. Calculate checksums and build deterministic manifests.
5. Transfer validated files into Cloud Storage.
6. Load the Bronze warehouse layer.
7. Apply dbt transformations and data quality tests.
8. Publish business-ready analytical models.

## Layered architecture

Bronze preserves incoming source records and ingestion metadata.

Silver standardizes records, types, and source relationships.

Gold and dbt marts provide dimensions, facts, revenue metrics,
customer summaries, product performance, and conversion analysis.

## Idempotency and recovery

The local implementation uses durable ingestion checkpoints,
overlapping extraction windows, deterministic file identities,
retry handling, and manifest-level reconciliation.

Repeated executions against unchanged input are validated
to prevent duplicate ingestion and uploads.

## Security

The target cloud architecture uses private database networking,
TLS verification, encrypted storage, restricted bucket access,
dataset-scoped IAM, temporary AWS credentials, and dedicated
secret access.

GitHub deployment federation is isolated from the ingestion
service account.

## Infrastructure and delivery

Terraform defines the AWS and GCP infrastructure resources.
Mock provider tests verify security and configuration properties.

GitHub Actions runs independent application, infrastructure,
and release-packaging workflows.

Deployment artifacts are associated with the source Git commit
and include integrity checksums.

## Engineering trade-offs

DuckDB and cloud emulators provide a zero-cloud-cost environment
for reproducible development.

Mocked API clients validate integration logic without cloud
credentials, but do not replace live interoperability testing.

The managed Composer configuration is intentionally disabled
by default. Its initial cloud execution strategy is a full
snapshot rather than persistent worker-level checkpointing.
