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
