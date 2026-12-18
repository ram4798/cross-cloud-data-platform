output "source_bucket_name" {
  value = aws_s3_bucket.source.bucket
}

output "postgres_hostname" {
  value = aws_db_instance.postgres.address
}

output "postgres_port" {
  value = aws_db_instance.postgres.port
}

output "postgres_database" {
  value = aws_db_instance.postgres.db_name
}

output "vpc_id" {
  value = aws_vpc.main.id
}

output "private_subnet_ids" {
  value = aws_subnet.private[*].id
}

output "pipeline_aws_role_arn" {
  value = try(aws_iam_role.gcp_pipeline[0].arn, null)
}

output "gcp_token_audience" {
  value = var.gcp_token_audience
}
