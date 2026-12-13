variable "name" {
  type = string
}

variable "github_repository" {
  description = "dono/repositorio"
  type        = string
}

variable "create_oidc_provider" {
  description = "false quando a conta já tem o provedor OIDC do GitHub."
  type        = bool
  default     = true
}

variable "ecr_repository_arns" {
  type = list(string)
}

variable "state_bucket_arn" {
  type = string
}
