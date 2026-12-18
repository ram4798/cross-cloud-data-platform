# Cross-Cloud Infrastructure

The infrastructure layer defines AWS operational data sources
and GCP analytical destinations using Terraform.

## AWS infrastructure

- VPC and isolated private subnets
- Restricted PostgreSQL security group
- Amazon RDS PostgreSQL 16
- Encrypted database storage
- AWS-managed database master credentials
- Automated database backups
- Versioned and encrypted S3 source bucket
- S3 public access and insecure transport prevention

## GCP infrastructure

- Required Google Cloud APIs
- Cloud Storage raw ingestion bucket
- Uniform bucket-level access
- Public access prevention
- Object versioning
- BigQuery Bronze, Silver and Gold datasets
- dbt default, staging, intermediate and marts datasets

## Directory structure

    terraform/
      aws/
        versions.tf
        variables.tf
        network.tf
        s3.tf
        rds.tf
        outputs.tf
        tests/
      gcp/
        versions.tf
        variables.tf
        apis.tf
        storage.tf
        bigquery.tf
        outputs.tf
        tests/

## Local infrastructure validation

Terraform 1.7 or newer is required. Development and CI use
Terraform 1.17.3.

For AWS:

    terraform -chdir=terraform/aws init -backend=false
    terraform -chdir=terraform/aws fmt -check -recursive
    terraform -chdir=terraform/aws validate
    terraform -chdir=terraform/aws test

For GCP:

    terraform -chdir=terraform/gcp init -backend=false
    terraform -chdir=terraform/gcp fmt -check -recursive
    terraform -chdir=terraform/gcp validate
    terraform -chdir=terraform/gcp test

## Automated testing

Terraform mock providers validate the infrastructure
configuration without cloud credentials or resource creation.

GitHub Actions independently validates the AWS and GCP
configurations on Linux runners.

Provider dependency lock files are committed for reproducibility.

## Security and deployment boundaries

The database is private and requires an approved network path.
A production deployment requires cross-cloud networking,
database reader provisioning, application IAM permissions,
and a secured Terraform state backend.

Example variable files contain placeholders only.

Actual AWS and GCP resources have not been provisioned or
validated against live cloud APIs.

Running terraform apply may incur cloud charges and is not
part of the zero-cost local development workflow.
