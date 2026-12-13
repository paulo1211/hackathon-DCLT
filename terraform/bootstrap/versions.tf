terraform {
  required_version = ">= 1.10.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  # O bucket do state não pode guardar o próprio state antes de existir; este
  # stack pequeno usa state local, que não vai para o Git.
}
