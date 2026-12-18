output "project_id" {
  value = var.project_id
}

output "raw_bucket_name" {
  value = google_storage_bucket.raw.name
}

output "bigquery_location" {
  value = var.location
}

output "bigquery_datasets" {
  value = {
    for name, dataset in google_bigquery_dataset.warehouse :
    name => dataset.dataset_id
  }
}

output "pipeline_service_account" {
  value = google_service_account.pipeline.email
}

output "pipeline_service_account_unique_id" {
  value = google_service_account.pipeline.unique_id
}

output "postgres_password_secret_id" {
  value = google_secret_manager_secret.postgres_password.secret_id
}

output "composer_environment_name" {
  value = try(
    google_composer_environment.pipeline[0].name,
    null
  )
}

output "composer_dag_bucket_prefix" {
  value = try(
    google_composer_environment.pipeline[0].config[0].dag_gcs_prefix,
    null
  )
}

output "github_workload_identity_provider" {
  value = try(
    google_iam_workload_identity_pool_provider.github[0].name,
    null
  )
}

output "github_deployment_service_account" {
  value = try(
    google_service_account.deployer[0].email,
    null
  )
}
