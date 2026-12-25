variable "name" {
  description = "Prefixo dos recursos."
  type        = string
  default     = "solidarytech"
}

variable "environment" {
  description = "Nome curto do ambiente (primary, dr)."
  type        = string
}

variable "vpc_cidr" {
  type = string
}

variable "kubernetes_version" {
  type = string
}

variable "use_lab_role" {
  type    = bool
  default = false
}

variable "node_instance_types" {
  type = list(string)
}

variable "node_capacity_type" {
  type    = string
  default = "ON_DEMAND"
}

variable "node_min_size" {
  type = number
}

variable "node_desired_size" {
  type = number
}

variable "node_max_size" {
  type = number
}

variable "eks_public_access_cidrs" {
  type    = list(string)
  default = ["0.0.0.0/0"]
}

variable "eks_extra_admin_arns" {
  type    = list(string)
  default = []
}

variable "rds_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "rds_multi_az" {
  type    = bool
  default = false
}

variable "ephemeral" {
  description = "Ambiente de teste criado e destruído no mesmo dia: sem snapshot final e com repositórios ECR apagáveis."
  type        = bool
  default     = true
}

variable "ecr_replication_regions" {
  type    = list(string)
  default = []
}

variable "create_ecr" {
  description = "false na região de DR, que recebe as imagens por replicação."
  type        = bool
  default     = true
}

variable "github_repository" {
  type = string
}

variable "create_github_oidc" {
  description = "Roles para o GitHub Actions via OIDC. Desligado no modo AWS Academy."
  type        = bool
  default     = true
}

variable "create_github_oidc_provider" {
  type    = bool
  default = true
}

variable "state_bucket" {
  type = string
}

variable "budget_monthly_usd" {
  type    = number
  default = 20
}

variable "budget_emails" {
  description = "Vazio desliga o orçamento (o AWS Academy não permite criá-lo)."
  type        = list(string)
  default     = []
}

variable "activate_cost_allocation_tags" {
  type    = bool
  default = false
}

variable "gitops_repo_url" {
  type = string
}

variable "gitops_revision" {
  type    = string
  default = "main"
}

variable "alert_webhook_url" {
  description = "Webhook do canal de alertas. Passe por TF_VAR_alert_webhook_url, nunca no tfvars versionado."
  type        = string
  default     = ""
  sensitive   = true
}

variable "newrelic_license_key" {
  description = "License key do New Relic. Passe por TF_VAR_newrelic_license_key."
  type        = string
  default     = ""
  sensitive   = true
}
