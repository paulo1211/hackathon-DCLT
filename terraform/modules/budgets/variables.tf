variable "name" {
  type = string
}

variable "monthly_limit_usd" {
  type = number
}

variable "notification_emails" {
  type = list(string)

  validation {
    condition     = length(var.notification_emails) > 0
    error_message = "Informe ao menos um e-mail para os alertas de custo."
  }
}

variable "cost_filter_tag" {
  description = "Tag usada para limitar o orçamento aos recursos do projeto (chave=valor)."
  type = object({
    key   = string
    value = string
  })
}

variable "activate_cost_allocation_tags" {
  type    = bool
  default = false
}
