resource "google_storage_bucket" "raw" {
  name          = var.raw_bucket_name
  project       = var.project_id
  location      = var.location
  storage_class = "STANDARD"

  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false

  versioning {
    enabled = true
  }

  labels = {
    project     = "cross-cloud-data-platform"
    environment = var.environment
    managed_by  = "terraform"
    layer       = "raw"
  }

  depends_on = [
    google_project_service.required["storage.googleapis.com"]
  ]
}
