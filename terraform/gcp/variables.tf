variable "project_id" {
  description = "Existing GCP project ID"
  type        = string
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "location" {
  description = "Shared location for Cloud Storage and BigQuery"
  type        = string
  default     = "US"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "raw_bucket_name" {
  description = "Globally unique Cloud Storage raw bucket name"
  type        = string
}

variable "raw_dataset_id" {
  description = "BigQuery Bronze dataset"
  type        = string
  default     = "bronze"

  validation {
    condition     = can(regex("^[A-Za-z_][A-Za-z0-9_]*$", var.raw_dataset_id))
    error_message = "Provide a valid BigQuery dataset identifier."
  }
}
