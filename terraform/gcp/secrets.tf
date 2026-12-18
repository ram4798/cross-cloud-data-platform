resource "google_secret_manager_secret" "postgres_password" {
  project   = var.project_id
  secret_id = "cross-cloud-postgres-reader-password"

  replication {
    auto {}
  }

  labels = {
    project     = "cross-cloud-data-platform"
    environment = var.environment
    managed_by  = "terraform"
  }

  depends_on = [
    google_project_service.identity["secretmanager.googleapis.com"]
  ]
}

resource "google_secret_manager_secret_iam_member" "pipeline_password" {
  project   = var.project_id
  secret_id = google_secret_manager_secret.postgres_password.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.pipeline.email}"
}
