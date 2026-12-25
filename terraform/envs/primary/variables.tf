variable "region" {
  type    = string
  default = "us-east-1"
}

variable "allowed_account_ids" {
  description = "Contas AWS em que este ambiente pode ser aplicado."
  type        = list(string)

  validation {
    condition     = length(var.allowed_account_ids) > 0
    error_message = "Informe a conta AWS do projeto em allowed_account_ids."
  }
}

variable "tags" {
  description = "Tags obrigatórias da política de FinOps."
  type = object({
    project     = string
    environment = string
    cost_center = string
    owner       = string
  })
  default = {
    project     = "SolidaryTech"
    environment = "Production"
    cost_center = "NGO-Core"
    owner       = "time-plataforma"
  }

  validation {
    condition     = alltrue([for v in values(var.tags) : length(trimspace(v)) > 0])
    error_message = "Nenhuma tag obrigatória pode ficar vazia."
  }

  validation {
    condition     = var.tags.project == "SolidaryTech" && var.tags.cost_center == "NGO-Core"
    error_message = "Project deve ser SolidaryTech e CostCenter deve ser NGO-Core."
  }
}

variable "use_lab_role" {
  description = "true numa conta AWS Academy (Learner Lab)."
  type        = bool
  default     = false
}

variable "kubernetes_version" {
  type    = string
  default = "1.34"
}

# t3.large: a stack de observabilidade (Prometheus, Loki, Tempo, Grafana) não cabe em t3.medium
variable "node_instance_types" {
  type    = list(string)
  default = ["t3.large"]
}

variable "node_capacity_type" {
  type    = string
  default = "ON_DEMAND"
}

variable "eks_public_access_cidrs" {
  type    = list(string)
  default = ["0.0.0.0/0"]
}

variable "eks_extra_admin_arns" {
  type    = list(string)
  default = []
}

variable "ephemeral" {
  type    = bool
  default = true
}

variable "github_repository" {
  type    = string
  default = "paulo1211/hackathon-DCLT"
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
  type    = list(string)
  default = []
}

variable "dr_region" {
  description = "Região que recebe as imagens do ECR por replicação. Vazio desliga."
  type        = string
  default     = "us-west-2"
}

variable "alert_webhook_url" {
  description = "Webhook do canal de alertas. Passe por TF_VAR_alert_webhook_url."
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
