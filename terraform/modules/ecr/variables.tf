variable "repositories" {
  description = "Nome do repositório => valor da tag Service."
  type        = map(string)
}

variable "keep_last_images" {
  type    = number
  default = 15
}

variable "force_delete" {
  description = "Permite destruir o repositório com imagens dentro (ambiente de teste)."
  type        = bool
  default     = false
}

variable "replication_regions" {
  description = "Regiões que recebem cópia das imagens (DR)."
  type        = list(string)
  default     = []
}
