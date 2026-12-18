mock_provider "aws" {}

variables {
  source_bucket_name = "cross-cloud-mock-source"
}

run "secure_s3_configuration" {
  command = plan

  assert {
    condition = (
      aws_s3_bucket_public_access_block.source.block_public_acls &&
      aws_s3_bucket_public_access_block.source.block_public_policy &&
      aws_s3_bucket_public_access_block.source.ignore_public_acls &&
      aws_s3_bucket_public_access_block.source.restrict_public_buckets
    )
    error_message = "S3 must block all public access."
  }

  assert {
    condition     = aws_s3_bucket_versioning.source.versioning_configuration[0].status == "Enabled"
    error_message = "S3 versioning must be enabled."
  }

  assert {
    condition     = aws_s3_bucket.source.force_destroy == false
    error_message = "Forced bucket deletion must be disabled."
  }
}

run "secure_postgres_configuration" {
  command = plan

  assert {
    condition     = aws_db_instance.postgres.publicly_accessible == false
    error_message = "PostgreSQL must not be publicly accessible."
  }

  assert {
    condition     = aws_db_instance.postgres.storage_encrypted
    error_message = "PostgreSQL storage must be encrypted."
  }

  assert {
    condition     = aws_db_instance.postgres.manage_master_user_password
    error_message = "Database credentials must be managed by AWS."
  }

  assert {
    condition     = aws_db_instance.postgres.deletion_protection
    error_message = "Database deletion protection must be enabled."
  }

  assert {
    condition     = length(aws_subnet.private) == 2
    error_message = "Two private subnets are required."
  }

  assert {
    condition     = length(aws_vpc_security_group_ingress_rule.postgres) == 0
    error_message = "Default configuration must not allow database ingress."
  }
}

run "restricted_database_access" {
  command = plan

  variables {
    postgres_client_cidrs = ["10.20.0.0/24"]
  }

  assert {
    condition     = length(aws_vpc_security_group_ingress_rule.postgres) == 1
    error_message = "Only the approved client network should be allowed."
  }

  assert {
    condition     = aws_vpc_security_group_ingress_rule.postgres["10.20.0.0/24"].from_port == 5432
    error_message = "Only PostgreSQL access should be allowed."
  }
}
