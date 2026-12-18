# Project Verification

## Synthetic dataset

| Source | Records |
|---|---:|
| Customers | 1000 |
| Products | 200 |
| Orders | 5000 |
| Order items | 15000 |
| Payments | 5000 |
| Events | 20000 |
| Total | 46200 |

## Ingestion verification

- Initial Parquet files: 57
- Destination records: 46200
- Repeated uploads: 0
- Previously ingested files skipped: 57
- Checksum validation: passed
- Manifest reconciliation: passed
- Deterministic manifest verification: passed

## Warehouse verification

- Bronze ingestion: passed
- Silver and Gold transformations: passed
- Relationship validation: passed
- Revenue reconciliation: passed
- Repeatable warehouse execution: passed
- dbt models: 16
- dbt data quality tests: 49
- Reference warehouse models reconciled: 14

## Automated tests

- Python: 116 passed
- AWS Terraform: 6 passed
- GCP Terraform: 10 passed
- Local Airflow integration: passed
- Managed Composer DAG import: passed

## GitHub workflow evidence

Successful Phase 11 workflow runs:

- Continuous Integration: 50387158878
- Terraform Infrastructure CI: 50387158817
- Cloud Deployment: 50387158804

The Cloud Deployment workflow successfully created a release
artifact. The optional live deployment job was skipped.

Downloaded release files passed SHA-256 verification:

- cross_cloud_runtime.zip
- cross_cloud_managed.py
- COMMIT.txt

## Scope

These results describe local integration testing, mocked cloud
validation, and release artifact generation.

They do not represent a live AWS-to-GCP production deployment.
