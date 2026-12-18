# Release and Deployment Automation

## Continuous integration

GitHub Actions validates Python code, unit tests,
Docker integration, ingestion, warehouse processing,
dbt, Airflow and Terraform infrastructure.

## Release packaging

Every push to main builds a Composer release artifact containing:

- cross_cloud_runtime.zip
- cross_cloud_managed.py
- COMMIT.txt
- SHA256SUMS

Artifacts are named by Git commit SHA and retained for 14 days.

## Cloud deployment controls

Deployment is disabled by default.

An actual deployment requires:

- Manual workflow dispatch from main.
- deploy_to_cloud set to true.
- Repository variable ENABLE_CLOUD_DEPLOYMENT set to true.
- A configured cloud-deployment GitHub environment.
- An existing Composer environment and DAG bucket.
- Working Google Cloud identity federation.

Configure environment protection and required reviewers
where supported by the GitHub repository plan.

## Required configuration

- GCP_PROJECT_ID
- GCP_WORKLOAD_IDENTITY_PROVIDER
- GCP_DEPLOYMENT_SERVICE_ACCOUNT
- COMPOSER_DAG_GCS_PREFIX

Terraform defines the optional GitHub federation pool,
provider, deployment service account, and scoped permissions.

The Composer bucket must support conditional IAM bindings.

## Deployment boundaries

The deployment workflow uploads files to an existing Composer
environment. It does not execute Terraform apply or create
cloud infrastructure.

Before deploying an update, pause the existing DAG and review
the release and its compatibility. Runtime and DAG uploads
are separate operations, not an atomic deployment.

Live cloud deployment has not been performed.

In the zero-cost development environment, the build-release
job runs and the deploy-composer job remains skipped.
