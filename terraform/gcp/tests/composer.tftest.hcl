mock_provider "google" {}

variables {
  project_id      = "cross-cloud-mock"
  raw_bucket_name = "cross-cloud-mock-raw"
}

run "composer_disabled_by_default" {
  command = plan

  assert {
    condition     = length(google_composer_environment.pipeline) == 0
    error_message = "Composer must not be enabled by default."
  }

  assert {
    condition     = length(google_project_iam_member.composer_worker) == 0
    error_message = "Composer worker permissions must only exist when enabled."
  }
}

run "private_composer_configuration" {
  command = plan

  variables {
    enable_composer = true

    composer_network_attachment = "projects/cross-cloud-mock/regions/us-central1/networkAttachments/test-attachment"

    composer_source_config = {
      aws_role_arn         = "arn:aws:iam::123456789012:role/mock-ingestion"
      aws_region           = "us-east-1"
      aws_s3_bucket        = "mock-source-bucket"
      postgres_host        = "postgres.example.internal"
      postgres_sslrootcert = "/home/airflow/gcs/dags/cross_cloud_runtime/certs/rds-ca.pem"
    }
  }

  assert {
    condition     = length(google_composer_environment.pipeline) == 1
    error_message = "Explicit configuration must enable Composer."
  }

  assert {
    condition     = google_composer_environment.pipeline[0].config[0].enable_private_environment
    error_message = "Composer must use private networking."
  }

  assert {
    condition     = google_composer_environment.pipeline[0].config[0].environment_size == "ENVIRONMENT_SIZE_SMALL"
    error_message = "Default Composer sizing must remain small."
  }

  assert {
    condition     = google_project_iam_member.composer_worker[0].role == "roles/composer.worker"
    error_message = "Composer requires its designated worker role."
  }
}
