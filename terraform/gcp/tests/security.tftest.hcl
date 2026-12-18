mock_provider "google" {}

variables {
  project_id      = "cross-cloud-mock"
  raw_bucket_name = "cross-cloud-mock-raw"
}

run "secure_cloud_storage" {
  command = plan

  assert {
    condition     = google_storage_bucket.raw.uniform_bucket_level_access
    error_message = "Uniform bucket-level access must be enabled."
  }

  assert {
    condition     = google_storage_bucket.raw.public_access_prevention == "enforced"
    error_message = "Public access prevention must be enforced."
  }

  assert {
    condition     = google_storage_bucket.raw.versioning[0].enabled
    error_message = "Bucket versioning must be enabled."
  }

  assert {
    condition     = google_storage_bucket.raw.force_destroy == false
    error_message = "Forced bucket deletion must be disabled."
  }
}

run "bigquery_warehouse_configuration" {
  command = plan

  assert {
    condition     = length(google_bigquery_dataset.warehouse) == 7
    error_message = "All seven warehouse datasets must exist."
  }

  assert {
    condition = alltrue([
      for name in [
        "bronze",
        "silver",
        "gold",
        "dbt",
        "dbt_staging",
        "dbt_intermediate",
        "dbt_marts"
      ] : contains(keys(google_bigquery_dataset.warehouse), name)
    ])
    error_message = "Required warehouse datasets are missing."
  }

  assert {
    condition = alltrue([
      for dataset in google_bigquery_dataset.warehouse :
      dataset.delete_contents_on_destroy == false
    ])
    error_message = "Dataset contents must be protected."
  }

  assert {
    condition = alltrue([
      for dataset in google_bigquery_dataset.warehouse :
      dataset.location == google_storage_bucket.raw.location
    ])
    error_message = "Storage and BigQuery locations must match."
  }
}

run "required_google_apis" {
  command = plan

  assert {
    condition     = length(google_project_service.required) == 3
    error_message = "All required cloud APIs must be configured."
  }

  assert {
    condition = alltrue([
      for service in google_project_service.required :
      service.disable_on_destroy == false
    ])
    error_message = "Destroying infrastructure must not disable shared APIs."
  }
}
