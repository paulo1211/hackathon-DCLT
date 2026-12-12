variable "queue_name" {
  type = string
}

variable "max_receive_count" {
  description = "Tentativas de processamento antes de a mensagem ir para a DLQ."
  type        = number
  default     = 5
}

variable "message_retention_seconds" {
  type    = number
  default = 345600
}
