mock_provider "google" {}

variables {
  project_id      = "cross-cloud-mock"
  raw_bucket_name = "cross-cloud-mock-raw"
}

run "deployment_disabled_by_default" {
  command = plan

  assert {
    condition     = length(google_service_account.deployer) == 0
    error_message = "Deployment identity must be disabled by default."
  }

  assert {
    condition     = length(google_iam_workload_identity_pool.github) == 0
    error_message = "Federation must require explicit configuration."
  }
}

run "restricted_github_deployment_identity" {
  command = plan

  variables {
    github_deployment_config = {
      repository_id = "123456789"
      owner_id      = "987654321"
      dag_bucket    = "mock-composer-dags"
    }
  }

  assert {
    condition     = length(google_service_account.deployer) == 1
    error_message = "A dedicated deployment identity is required."
  }

  assert {
    condition     = google_service_account_iam_member.github_deployer[0].role == "roles/iam.workloadIdentityUser"
    error_message = "GitHub must use federated identity."
  }

  assert {
    condition     = google_storage_bucket_iam_member.deployment_objects[0].bucket == "mock-composer-dags"
    error_message = "Deployment permissions must target the Composer bucket."
  }

  assert {
    condition = strcontains(
      google_iam_workload_identity_pool_provider.github[0].attribute_condition,
      "refs/heads/main"
    )
    error_message = "Deployment must be restricted to main."
  }
}
