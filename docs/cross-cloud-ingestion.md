# Cross-Cloud Ingestion

## Architecture

PostgreSQL and S3 source records are extracted,
validated and serialized into local Parquet files.

The GCS transfer service uploads these files into
a raw object storage layer.

## Destination Layout

    gs://ecommerce-raw/
        raw/
            postgresql/
                customers/
                products/
                orders/
                order_items/
                payments/
            s3/
                events/
        manifests/

## Upload and Recovery

Objects use deterministic paths.

Conditional object creation reduces overwrite risks.
Existing objects are downloaded and checked against
their expected SHA-256 checksum.

Identical objects are skipped on repeated execution.
Conflicting object content causes the transfer to fail.

The manifest is published only after all listed files
have been successfully verified.

## Manifest

Each manifest contains:

- Relative source paths
- Destination object paths
- Record counts
- File sizes
- SHA-256 checksums
- Aggregate reconciliation totals

Manifest identifiers are derived from manifest content.

## Execution

    make ingest
    make upload-gcs

## Integration Testing

    make check-gcs

The integration test creates isolated local ingestion
state and a temporary GCS emulator bucket.

It validates initial upload, unchanged-source reruns,
destination checksums, record counts and manifest
reconciliation.

## Current Limitations

The service uses the local GCS emulator.

Production IAM and managed-cloud behavior require
separate validation.

Local staging files must be retained until destination
transfer has been verified.

Files are transferred sequentially. Concurrent writers
and distributed transactions are not yet supported.

Full-file checksum verification is appropriate for
this demonstration dataset. Larger production datasets
require streaming or native checksum verification.
