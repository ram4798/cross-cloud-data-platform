# Cross-Cloud IAM and Authentication

## AWS identity

The AWS ingestion role trusts a specified Google service account
through OpenID Connect federation.

AWS STS exchanges the Google identity token for temporary
AWS credentials.

The role policy permits:

- Listing the designated S3 source bucket.
- Reading source objects.
- Retrieving the source bucket location.

The role does not grant source object write or delete permissions.

Federation is disabled until a trusted service account unique
identifier is explicitly supplied.

## Google Cloud identity

A dedicated pipeline service account receives:

- Cloud Storage object creator and viewer permissions.
- Bucket metadata read permission.
- BigQuery job execution permission.
- Dataset-scoped BigQuery editing permissions.
- Access to the designated PostgreSQL password secret.

When Composer is enabled, its required worker role adds
operational permissions.

## Database security

PostgreSQL uses private networking, encrypted storage, and TLS
certificate verification.

A dedicated platform_reader database account must be provisioned
before live deployment.

The database master account is not used for ingestion.

## Runtime authentication

The federated pipeline runner obtains:

1. A Google identity token.
2. Temporary AWS STS credentials.
3. The PostgreSQL password from Google Secret Manager.

Credentials are passed through an isolated child process
environment. They are not committed or written to runtime files.

Temporary AWS sessions are limited to one hour. Automatic
credential refresh is not currently implemented.

## Offline validation

    python scripts/run_federated_pipeline.py
    python -m pytest tests/test_federated_pipeline.py -v

The default execution mode performs no cloud API calls.

IAM policies and authentication behavior have been validated
with mocked providers and SDK clients. Live identity federation
and token claims remain unverified.
