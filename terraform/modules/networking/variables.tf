variable "name" {
  type = string
}

variable "cidr_block" {
  type = string
}

variable "az_count" {
  type    = number
  default = 2

  validation {
    condition     = var.az_count >= 2
    error_message = "O EKS exige subnets em pelo menos duas zonas."
  }
}

variable "cluster_name" {
  description = "Usado nas tags que o AWS Load Balancer Controller procura nas subnets."
  type        = string
}

variable "single_nat_gateway" {
  description = "Um NAT para todas as zonas custa menos, mas a saída para a internet depende de uma zona só."
  type        = bool
  default     = true
}

variable "flow_logs_retention_days" {
  type    = number
  default = 7
}

variable "enable_flow_logs" {
  description = "Desligado no modo AWS Academy, que não permite criar a role dos flow logs."
  type        = bool
  default     = true
}
