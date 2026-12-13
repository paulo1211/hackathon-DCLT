variable "namespace" {
  type    = string
  default = "solidarytech"
}

variable "name_prefix" {
  description = "Prefixo dos segredos no Secrets Manager."
  type        = string
}

variable "region" {
  type = string
}

variable "db_host" {
  type = string
}

variable "db_port" {
  type = number
}

variable "db_master_username" {
  type = string
}

variable "db_master_password" {
  type      = string
  sensitive = true
}

variable "databases" {
  description = "Serviço => usuário e banco no Postgres."
  type = map(object({
    user     = string
    database = string
  }))
}

variable "aws_settings" {
  description = "Variáveis de ambiente com os recursos AWS, entregues aos pods pelo ConfigMap aws-resources."
  type        = map(string)
}
