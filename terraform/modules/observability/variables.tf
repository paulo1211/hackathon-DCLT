variable "namespace" {
  type    = string
  default = "observability"
}

variable "alert_webhook_url" {
  description = "Webhook do canal de alertas (Discord). Vazio: o Alertmanager sobe, mas não entrega."
  type        = string
  default     = ""
  sensitive   = true
}

variable "newrelic_license_key" {
  description = "License key de ingestão do New Relic. Vazia: nada é enviado ao New Relic."
  type        = string
  default     = ""
  sensitive   = true
}
