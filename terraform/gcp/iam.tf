resource "google_project_service" "identity" {
  for_each = toset([
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "secretmanager.googleapis.com"
  ])

  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

resource "google_service_account" "pipeline" {
  project      = var.project_id
  account_id   = "cross-cloud-pipeline"
  display_name = "Cross Cloud Data Pipeline"

  depends_on = [
    google_project_service.identity["iam.googleapis.com"]
  ]
}

resource "google_storage_bucket_iam_member" "pipeline_objects" {
  for_each = toset([
    "roles/storage.objectCreator",
    "roles/storage.objectViewer"
  ])

  bucket = google_storage_bucket.raw.name
  role   = each.value
  member = "serviceAccount:${google_service_account.pipeline.email}"
}

resource "google_project_iam_custom_role" "bucket_metadata_reader" {
  project     = var.project_id
  role_id     = "crossCloudBucketMetadataReader"
  title       = "Cross Cloud Bucket Metadata Reader"
  description = "Read bucket metadata without administrative access"

  permissions = [
    "storage.buckets.get"
  ]

  depends_on = [
    google_project_service.identity["iam.googleapis.com"]
  ]
}

resource "google_storage_bucket_iam_member" "pipeline_metadata" {
  bucket = google_storage_bucket.raw.name
  role   = google_project_iam_custom_role.bucket_metadata_reader.name
  member = "serviceAccount:${google_service_account.pipeline.email}"
}

resource "google_project_iam_member" "pipeline_jobs" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.pipeline.email}"
}

resource "google_bigquery_dataset_iam_member" "pipeline_datasets" {
  for_each = google_bigquery_dataset.warehouse

  project    = var.project_id
  dataset_id = each.value.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.pipeline.email}"
}
