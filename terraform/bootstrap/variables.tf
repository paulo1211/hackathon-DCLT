variable "region" {
  type    = string
  default = "us-east-1"
}

variable "allowed_account_ids" {
  type = list(string)
}

variable "noncurrent_version_days" {
  description = "Por quanto tempo as versões antigas do state ficam guardadas."
  type        = number
  default     = 90
}

variable "use_lab_role" {
  description = "Conta AWS Academy (Learner Lab): cria o bucket pela CLI por causa da SCP."
  type        = bool
  default     = false
}
