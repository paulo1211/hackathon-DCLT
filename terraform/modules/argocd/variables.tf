variable "chart_version" {
  type    = string
  default = "10.20.9"
}

variable "apps_chart_version" {
  type    = string
  default = "2.0.10"
}

variable "repo_url" {
  type = string
}

variable "target_revision" {
  type    = string
  default = "main"
}

variable "apps_path" {
  description = "Pasta do repositório com as Applications do ambiente (app-of-apps)."
  type        = string
}
