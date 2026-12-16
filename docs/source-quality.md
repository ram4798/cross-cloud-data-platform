# Source Data Quality

## Overview

The source validation framework verifies PostgreSQL
and S3 data before cross-cloud ingestion.

## Quality Dimensions

- Completeness
- Uniqueness
- Schema validity
- Referential integrity
- Financial reconciliation
- Partition consistency
- File metadata consistency

## Baseline Dataset

- PostgreSQL records: 26,200
- S3 events: 20,000
- S3 files: 30
- Combined records: 46,200

## Execution

    make validate-sources

To rebuild the initial source dataset:

    make seed-all

## Reporting

Validation results are written to:

    data/quality/source_quality_report.json

The report contains expected values, actual values,
individual check results and overall execution status.

## Failure Handling

Failed checks produce a nonzero process exit code.
This allows orchestration systems to block downstream
tasks when source data is invalid.

## Testing

Automated unit tests cover successful checks,
failed checks and invalid event schemas.

## Limitations

Exact record-count checks apply to the initial
synthetic baseline dataset.

Incremental ingestion will require configurable
batch-level quality thresholds.

This implementation validates local source systems.
Production AWS services have not yet been validated.
