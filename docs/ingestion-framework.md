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
