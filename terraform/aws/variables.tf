variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "name_prefix" {
  type    = string
  default = "cross-cloud-dev"
}

variable "source_bucket_name" {
  description = "Globally unique S3 source bucket name"
  type        = string
}

variable "vpc_cidr" {
  type    = string
  default = "10.10.0.0/16"
}

variable "availability_zones" {
  type    = list(string)
  default = ["us-east-1a", "us-east-1b"]

  validation {
    condition     = length(distinct(var.availability_zones)) == 2
    error_message = "Provide two distinct availability zones."
  }
}

variable "postgres_client_cidrs" {
  description = "Approved PostgreSQL client network ranges"
  type        = set(string)
  default     = []

  validation {
    condition = alltrue([
      for cidr in var.postgres_client_cidrs :
      can(cidrnetmask(cidr)) &&
      try(tonumber(split("/", cidr)[1]) >= 16, false)
    ])
    error_message = "Provide restricted IPv4 CIDRs with prefix lengths of 16 or greater."
  }
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "db_name" {
  type    = string
  default = "ecommerce"
}

variable "db_admin_username" {
  type    = string
  default = "platform_admin"
}

variable "gcp_service_account_unique_id" {
  description = "Numeric unique ID of the trusted GCP service account"
  type        = string
  default     = null

  validation {
    condition = (
      var.gcp_service_account_unique_id == null ||
      can(regex("^[0-9]+$", var.gcp_service_account_unique_id))
    )
    error_message = "The GCP service account unique ID must be numeric."
  }
}

variable "gcp_token_audience" {
  description = "Expected audience of the Google identity token"
  type        = string
  default     = "https://cross-cloud-data-platform/aws"
}
