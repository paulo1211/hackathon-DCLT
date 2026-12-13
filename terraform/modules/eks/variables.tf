variable "name" {
  type = string
}

variable "kubernetes_version" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "use_lab_role" {
  description = "Modo AWS Academy: usa a LabRole no cluster e nos nós, porque o Learner Lab não deixa criar roles."
  type        = bool
  default     = false
}

variable "lab_role_name" {
  type    = string
  default = "LabRole"
}

variable "public_access_cidrs" {
  description = "Redes que alcançam o endpoint público da API do Kubernetes."
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "node_instance_types" {
  type    = list(string)
  default = ["t3.medium"]
}

variable "node_capacity_type" {
  type    = string
  default = "ON_DEMAND"

  validation {
    condition     = contains(["ON_DEMAND", "SPOT"], var.node_capacity_type)
    error_message = "Use ON_DEMAND ou SPOT."
  }
}

variable "node_min_size" {
  type    = number
  default = 2
}

variable "node_desired_size" {
  type    = number
  default = 2
}

variable "node_max_size" {
  type    = number
  default = 4
}

variable "node_disk_size_gb" {
  type    = number
  default = 30
}

variable "control_plane_log_types" {
  type    = list(string)
  default = ["api", "audit", "authenticator"]
}

variable "log_retention_days" {
  type    = number
  default = 7
}

variable "extra_admin_principal_arns" {
  description = "Outros usuários ou roles IAM com acesso de administrador ao cluster."
  type        = list(string)
  default     = []
}

variable "pod_identities" {
  description = "Roles por ServiceAccount via EKS Pod Identity. Ignorado no modo AWS Academy, em que os pods usam a role do nó."
  type = map(object({
    namespace       = string
    service_account = string
    policy_json     = string
  }))
  default = {}
}
