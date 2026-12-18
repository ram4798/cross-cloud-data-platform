variable "github_deployment_config" {
  description = "Optional GitHub federation configuration"

  type = object({
    repository_id = string
    owner_id      = string
    dag_bucket    = string
  })

  default = null

  validation {
    condition = var.github_deployment_config == null ? true : (
      can(regex("^[0-9]+$", var.github_deployment_config.repository_id)) &&
      can(regex("^[0-9]+$", var.github_deployment_config.owner_id))
    )
    error_message = "GitHub repository and owner IDs must be numeric."
  }
}
