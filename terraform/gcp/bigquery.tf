locals {
  datasets = {
    (var.raw_dataset_id) = "Raw operational data and ingestion history"
    silver               = "Cleansed and standardized operational data"
    gold                 = "Business-ready analytical tables"
    dbt                  = "Default dbt dataset"
    dbt_staging          = "dbt staging models"
    dbt_intermediate     = "dbt intermediate transformation models"
    dbt_marts            = "Business facts and dimensions"
  }
}

resource "google_bigquery_dataset" "warehouse" {
  for_each = local.datasets

  project     = var.project_id
  dataset_id  = each.key
  description = each.value
  location    = var.location

  delete_contents_on_destroy = false

  labels = {
    project     = "cross-cloud-data-platform"
    environment = var.environment
    managed_by  = "terraform"
  }

  depends_on = [
    google_project_service.required["bigquery.googleapis.com"]
  ]
}
