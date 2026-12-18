# dbt Transformation Layer

## Overview

The dbt project transforms raw Bronze warehouse data
into validated analytical models.

DuckDB is used for local development and automated
integration testing.

A BigQuery target configuration is provided for future
GCP deployment.

## Architecture

Bronze sources
  -> Staging models
  -> Intermediate models
  -> Analytical marts

## Models

- 6 staging models
- 2 intermediate models
- 8 analytical mart models

## Data Quality

- Primary key uniqueness
- Not-null validation
- Referential integrity
- Payment cardinality
- Positive order quantities
- Nonnegative revenue
- Revenue reconciliation

The dbt outputs are compared against all 14 reference
Silver and Gold warehouse tables using bidirectional
row-level reconciliation.

## Local Execution

From the repository root:

    source .venv/bin/activate
    make dbt-build
    make check-dbt
    make dbt-docs

## Documentation and Lineage

To view the generated documentation locally:

    dbt docs serve --project-dir dbt --profiles-dir dbt --port 8085

## Cloud Deployment

The BigQuery profile is included as a deployment
configuration template.

Actual BigQuery execution, authentication, IAM,
and Cloud Composer deployment require a configured
GCP environment and have not been validated locally.

## CI Integration

GitHub Actions executes the dbt transformations,
data quality tests, and warehouse reconciliation
as part of the warehouse integration test.
