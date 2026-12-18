mock_provider "aws" {}

variables {
  source_bucket_name = "cross-cloud-mock-source"
}

run "federation_disabled_by_default" {
  command = plan

  assert {
    condition     = length(aws_iam_role.gcp_pipeline) == 0
    error_message = "Federation must require an explicit trusted identity."
  }
}

run "restricted_google_identity" {
  command = plan

  variables {
    gcp_service_account_unique_id = "123456789012345678901"
  }

  assert {
    condition     = length(aws_iam_role.gcp_pipeline) == 1
    error_message = "The federation role must be configured."
  }

  assert {
    condition = (
      jsondecode(aws_iam_role.gcp_pipeline[0].assume_role_policy)
      .Statement[0].Principal.Federated == "accounts.google.com"
    )
    error_message = "Only the Google federated identity provider is allowed."
  }

  assert {
    condition = (
      jsondecode(aws_iam_role.gcp_pipeline[0].assume_role_policy)
      .Statement[0].Condition.StringEquals["accounts.google.com:sub"]
      == var.gcp_service_account_unique_id
    )
    error_message = "The role must trust only the specified service account."
  }

  assert {
    condition = (
      jsondecode(aws_iam_role.gcp_pipeline[0].assume_role_policy)
      .Statement[0].Condition.StringEquals["accounts.google.com:oaud"]
      == var.gcp_token_audience
    )
    error_message = "The expected token audience must be enforced."
  }

  assert {
    condition     = aws_iam_role.gcp_pipeline[0].max_session_duration == 3600
    error_message = "Temporary AWS sessions must be limited to one hour."
  }
}

run "read_only_s3_permissions" {
  command = plan

  variables {
    gcp_service_account_unique_id = "123456789012345678901"
  }

  assert {
    condition = (
      toset(flatten([
        for statement in
        jsondecode(aws_iam_role_policy.pipeline_source_read[0].policy).Statement :
        statement.Action
        ])) == toset([
        "s3:ListBucket",
        "s3:GetBucketLocation",
        "s3:GetObject"
      ])
    )
    error_message = "Only source bucket read permissions are allowed."
  }

  assert {
    condition = (
      jsondecode(aws_iam_role_policy.pipeline_source_read[0].policy)
      .Statement[1].Resource ==
      "arn:aws:s3:::${var.source_bucket_name}/*"
    )
    error_message = "Object access must be limited to the designated bucket."
  }
}
