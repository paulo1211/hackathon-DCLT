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
