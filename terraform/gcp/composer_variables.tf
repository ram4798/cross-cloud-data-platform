variable "enable_composer" {
  description = "Explicitly enable paid Cloud Composer infrastructure"
  type        = bool
  default     = false
}

variable "composer_image_version" {
  description = "Composer runtime image; pin an available build before deployment"
  type        = string
  default     = "composer-3-airflow-2"
}

variable "composer_network_attachment" {
  description = "Existing VPC network attachment with cross-cloud connectivity"
  type        = string
  default     = null
}

variable "composer_pypi_packages" {
  description = "Runtime Python dependencies compatible with the selected Composer image"
  type        = map(string)
  default = {
    "Faker"                       = "<41,>=30"
    "PyYAML"                      = "<7.0,>=6.0"
    "boto3"                       = "<2.0,>=1.35"
    "dbt-bigquery"                = "<2,>=1.9"
    "dbt-core"                    = "<2,>=1.10.5"
    "dbt-duckdb"                  = "<2,>=1.9"
    "duckdb"                      = "<2,>=1.2"
    "google-cloud-bigquery"       = "<4,>=3.25"
    "google-cloud-secret-manager" = "<3,>=2.20"
    "google-cloud-storage"        = "<4.0,>=2.18"
    "psycopg"                     = "[binary]<4.0,>=3.2"
    "pyarrow"                     = "<25,>=18"
    "pydantic"                    = "<3.0,>=2.0"
    "python-dotenv"               = "<2.0,>=1.0"
  }
}

variable "composer_source_config" {
  description = "Non-secret AWS source connection configuration"

  type = object({
    aws_role_arn         = string
    aws_region           = string
    aws_s3_bucket        = string
    postgres_host        = string
    postgres_sslrootcert = string
  })

  default = null
}
