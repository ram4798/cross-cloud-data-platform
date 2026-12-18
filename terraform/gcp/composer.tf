resource "google_project_service" "composer" {
  count = var.enable_composer ? 1 : 0

  project            = var.project_id
  service            = "composer.googleapis.com"
  disable_on_destroy = false
}

resource "google_project_iam_member" "composer_worker" {
  count = var.enable_composer ? 1 : 0

  project = var.project_id
  role    = "roles/composer.worker"
  member  = "serviceAccount:${google_service_account.pipeline.email}"
}

resource "google_composer_environment" "pipeline" {
  count = var.enable_composer ? 1 : 0

  project = var.project_id
  name    = "cross-cloud-${var.environment}"
  region  = var.region

  labels = {
    project     = "cross-cloud-data-platform"
    environment = var.environment
    managed_by  = "terraform"
  }

  config {
    environment_size           = "ENVIRONMENT_SIZE_SMALL"
    enable_private_environment = true

    node_config {
      service_account             = google_service_account.pipeline.email
      composer_network_attachment = var.composer_network_attachment
    }

    software_config {
      image_version = var.composer_image_version
      pypi_packages = var.composer_pypi_packages

      env_variables = merge(
        {
          APP_ENV                     = "cloud"
          GCP_PROJECT_ID              = var.project_id
          GCS_BUCKET                  = var.raw_bucket_name
          BIGQUERY_PROJECT_ID         = var.project_id
          BIGQUERY_LOCATION           = var.location
          BIGQUERY_RAW_DATASET        = var.raw_dataset_id
          BIGQUERY_STAGING_DATASET    = "silver"
          BIGQUERY_ANALYTICS_DATASET  = "gold"
          POSTGRES_DB                 = "ecommerce"
          POSTGRES_USER               = "platform_reader"
          POSTGRES_PORT               = "5432"
          POSTGRES_SSLMODE            = "verify-full"
          POSTGRES_PASSWORD_SECRET_ID = google_secret_manager_secret.postgres_password.secret_id
          AWS_WEB_IDENTITY_AUDIENCE   = "https://cross-cloud-data-platform/aws"
        },
        var.composer_source_config == null ? {} : {
          AWS_ROLE_ARN         = var.composer_source_config.aws_role_arn
          AWS_DEFAULT_REGION   = var.composer_source_config.aws_region
          AWS_S3_BUCKET        = var.composer_source_config.aws_s3_bucket
          POSTGRES_HOST        = var.composer_source_config.postgres_host
          POSTGRES_SSLROOTCERT = var.composer_source_config.postgres_sslrootcert
        }
      )
    }
  }

  lifecycle {
    precondition {
      condition     = var.composer_network_attachment != null
      error_message = "Composer requires an approved VPC network attachment."
    }

    precondition {
      condition     = var.composer_source_config != null
      error_message = "Composer requires explicit AWS source configuration."
    }
  }

  depends_on = [
    google_project_service.composer,
    google_project_iam_member.composer_worker,
    google_storage_bucket_iam_member.pipeline_objects,
    google_storage_bucket_iam_member.pipeline_metadata,
    google_bigquery_dataset_iam_member.pipeline_datasets,
    google_project_iam_member.pipeline_jobs,
    google_secret_manager_secret_iam_member.pipeline_password
  ]
}
