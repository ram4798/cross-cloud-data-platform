locals {
  deployment_enabled = var.github_deployment_config != null
}

resource "google_project_service" "deployment_sts" {
  count = local.deployment_enabled ? 1 : 0

  project            = var.project_id
  service            = "sts.googleapis.com"
  disable_on_destroy = false
}

resource "google_service_account" "deployer" {
  count = local.deployment_enabled ? 1 : 0

  project      = var.project_id
  account_id   = "cross-cloud-deployer"
  display_name = "Cross Cloud GitHub Deployer"

  depends_on = [
    google_project_service.identity["iam.googleapis.com"]
  ]
}

resource "google_iam_workload_identity_pool" "github" {
  count = local.deployment_enabled ? 1 : 0

  project                   = var.project_id
  workload_identity_pool_id = "cross-cloud-github"
  display_name              = "Cross Cloud GitHub"

  depends_on = [
    google_project_service.deployment_sts,
    google_project_service.identity
  ]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  count = local.deployment_enabled ? 1 : 0

  project                            = var.project_id
  workload_identity_pool_id          = google_iam_workload_identity_pool.github[0].workload_identity_pool_id
  workload_identity_pool_provider_id = "github-actions"
  display_name                       = "GitHub Actions"

  attribute_mapping = {
    "google.subject"                = "assertion.sub"
    "attribute.repository_id"       = "assertion.repository_id"
    "attribute.repository_owner_id" = "assertion.repository_owner_id"
  }

  attribute_condition = join(" && ", [
    "assertion.repository_id == '${var.github_deployment_config.repository_id}'",
    "assertion.repository_owner_id == '${var.github_deployment_config.owner_id}'",
    "assertion.ref == 'refs/heads/main'",
    "assertion.environment == 'cloud-deployment'"
  ])

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account_iam_member" "github_deployer" {
  count = local.deployment_enabled ? 1 : 0

  service_account_id = google_service_account.deployer[0].name
  role               = "roles/iam.workloadIdentityUser"

  member = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github[0].name}/attribute.repository_id/${var.github_deployment_config.repository_id}"
}

resource "google_storage_bucket_iam_member" "deployment_objects" {
  count = local.deployment_enabled ? 1 : 0

  bucket = var.github_deployment_config.dag_bucket
  role   = "roles/storage.objectUser"
  member = "serviceAccount:${google_service_account.deployer[0].email}"

  condition {
    title = "composer_dags_only"

    expression = "resource.name.startsWith('projects/_/buckets/${var.github_deployment_config.dag_bucket}/objects/dags/')"
  }
}

resource "google_storage_bucket_iam_member" "deployment_metadata" {
  count = local.deployment_enabled ? 1 : 0

  bucket = var.github_deployment_config.dag_bucket
  role   = google_project_iam_custom_role.bucket_metadata_reader.name
  member = "serviceAccount:${google_service_account.deployer[0].email}"
}
