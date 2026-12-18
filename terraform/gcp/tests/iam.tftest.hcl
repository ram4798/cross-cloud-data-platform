mock_provider "google" {}

variables {
  project_id      = "cross-cloud-mock"
  raw_bucket_name = "cross-cloud-mock-raw"
}

run "scoped_storage_permissions" {
  command = plan

  assert {
    condition = (
      toset(keys(google_storage_bucket_iam_member.pipeline_objects)) ==
      toset([
        "roles/storage.objectCreator",
        "roles/storage.objectViewer"
      ])
    )
    error_message = "Storage permissions must be limited to creating and reading objects."
  }

  assert {
    condition = (
      toset(google_project_iam_custom_role.bucket_metadata_reader.permissions) ==
      toset(["storage.buckets.get"])
    )
    error_message = "The custom role must only permit bucket metadata reads."
  }
}

run "scoped_bigquery_permissions" {
  command = plan

  assert {
    condition     = google_project_iam_member.pipeline_jobs.role == "roles/bigquery.jobUser"
    error_message = "Only job execution permission is required at project level."
  }

  assert {
    condition     = length(google_bigquery_dataset_iam_member.pipeline_datasets) == 7
    error_message = "Permissions must cover the seven configured datasets."
  }

  assert {
    condition = alltrue([
      for grant in google_bigquery_dataset_iam_member.pipeline_datasets :
      grant.role == "roles/bigquery.dataEditor"
    ])
    error_message = "BigQuery editing permissions must be dataset-scoped."
  }
}

run "restricted_secret_access" {
  command = plan

  assert {
    condition     = google_secret_manager_secret_iam_member.pipeline_password.role == "roles/secretmanager.secretAccessor"
    error_message = "The pipeline must only receive secret access permissions."
  }

  assert {
    condition     = google_secret_manager_secret.postgres_password.secret_id == "cross-cloud-postgres-reader-password"
    error_message = "Database credentials must use a dedicated secret."
  }
}
