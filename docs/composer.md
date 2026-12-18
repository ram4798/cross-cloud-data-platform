# Google Cloud Composer

The managed Airflow deployment is defined through Terraform
and remains disabled by default to avoid cloud charges.

## Managed DAG

DAG ID: cross_cloud_managed

- Daily execution at 02:00 UTC.
- Maximum one active run.
- Two retries with a five-minute delay.
- Forty-five-minute execution timeout.
- Catchup disabled.
- Paused when first created.

## Runtime package

The deployment package contains:

- Python ingestion framework.
- Federated authentication runner.
- Cloud pipeline runner.
- BigQuery loading implementation.
- dbt project, models, and data quality tests.

Build:

    python scripts/build_composer_bundle.py

Validate DAG:

    .venv-airflow/bin/python orchestration/composer/check_dag.py

The resulting ZIP archive is stored under data/composer
and excluded from Git version control.

## Deployment prerequisites

- An existing AWS account and GCP project.
- Enabled cloud billing and an approved cost budget.
- A compatible Composer image and Python dependencies.
- Private cross-cloud network connectivity.
- An approved Composer VPC network attachment.
- A PostgreSQL read-only account.
- A trusted RDS certificate bundle.
- A configured Secret Manager secret.
- Verified AWS identity federation.

## Current limitations

The local Airflow pipeline supports persistent ingestion
checkpoints and repeatability validation.

The managed Composer DAG currently executes a full snapshot
using an isolated temporary directory for each run.

Persistent checkpoints across managed workers, live cloud
connectivity, and Composer dependency installation have not
been validated.

The Cloud Composer service has not been provisioned.
