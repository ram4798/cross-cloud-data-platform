locals {
  federation_enabled = var.gcp_service_account_unique_id != null

  source_bucket_arn = "arn:aws:s3:::${var.source_bucket_name}"
}

resource "aws_iam_role" "gcp_pipeline" {
  count = local.federation_enabled ? 1 : 0

  name                 = "${var.name_prefix}-gcp-ingestion"
  max_session_duration = 3600

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Federated = "accounts.google.com"
      }
      Action = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringEquals = {
          "accounts.google.com:aud"  = var.gcp_service_account_unique_id
          "accounts.google.com:oaud" = var.gcp_token_audience
          "accounts.google.com:sub"  = var.gcp_service_account_unique_id
        }
      }
    }]
  })
}

resource "aws_iam_role_policy" "pipeline_source_read" {
  count = local.federation_enabled ? 1 : 0

  name = "read-source-bucket"
  role = aws_iam_role.gcp_pipeline[0].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "ListSourceBucket"
        Effect = "Allow"
        Action = [
          "s3:ListBucket",
          "s3:GetBucketLocation"
        ]
        Resource = local.source_bucket_arn
      },
      {
        Sid    = "ReadSourceObjects"
        Effect = "Allow"
        Action = [
          "s3:GetObject"
        ]
        Resource = "${local.source_bucket_arn}/*"
      }
    ]
  })
}
