# Python Ingestion Framework

## Configuration

The platform uses centralized Pydantic settings
loaded from environment variables and .env files.

Environment variables take precedence over file values.

Credentials use SecretStr to reduce accidental exposure.

## Ingestion Defaults

- Batch size: 1000 records
- Maximum retries: 3
- Incremental overlap window: 5 minutes

These settings will be consumed by ingestion components
as they are implemented.

## Structured Logging

Logs are emitted as JSON to standard error.

Supported contextual fields include:

- run_id
- source
- table
- records
- duration_seconds
- status

Application code must not log credentials or raw
customer records.

## Security

Local endpoint validation prevents accidental use
of production cloud services during development.

Production authentication will be introduced separately.

## Testing

Unit tests cover configuration validation, environment
precedence, credential masking and structured logging.

## PostgreSQL Extraction

- Full and incremental extraction
- Composite timestamp and primary key watermarks
- Keyset pagination and configurable batch sizes
- Read-only repeatable-read transactions
- Parameterized SQL

## S3 Extraction

- Paginated object discovery
- Conditional object reads using ETags
- JSONL event schema validation
- Partition and record count validation

## Persistent State

SQLite stores PostgreSQL watermarks, processed S3
objects and ingestion audit records.

Checkpoints advance after successful Parquet writes.

## Local Ingestion

    make ingest

The initial baseline contains 46,200 records.
An unchanged-source rerun should ingest zero records.

## Parquet Storage

Data is written as Snappy-compressed Parquet using
temporary files and atomic renames.

Generated data and ingestion state are excluded from Git.

## Retry Handling

Transient file I/O failures use exponential backoff.
Invalid data and programming errors are not retried.

## Integration Testing

    make check-ingestion

The integration test uses isolated temporary state
and verifies initial ingestion, unchanged-source reruns,
Parquet reconciliation, checkpoints and audit records.

## Current Limitations

- Local, single-process execution
- No hard-delete capture
- Late-committing source transactions require overlap
  handling and downstream deduplication
- No distributed exactly-once guarantee
- Cloud deployment and IAM validation are pending
- Complete schema evolution is not yet implemented
