provider "aws" {
  region = var.region

  # Trava a execução na conta do projeto, seja qual for o profile carregado.
  allowed_account_ids = var.allowed_account_ids

  default_tags {
    tags = {
      Project     = var.tags.project
      Environment = var.tags.environment
      CostCenter  = var.tags.cost_center
      Owner       = var.tags.owner
      ManagedBy   = "Terraform"
      Region      = var.region
    }
  }
}

# Token novo a cada chamada: o de aws_eks_cluster_auth expira em 15 minutos,
# menos do que um apply com EKS e RDS leva.
locals {
  eks_exec = {
    api_version = "client.authentication.k8s.io/v1beta1"
    command     = "aws"
    args        = ["eks", "get-token", "--cluster-name", module.stack.cluster_name, "--region", var.region]
  }
}

provider "kubernetes" {
  host                   = module.stack.cluster_endpoint
  cluster_ca_certificate = base64decode(module.stack.cluster_ca_certificate)

  exec {
    api_version = local.eks_exec.api_version
    command     = local.eks_exec.command
    args        = local.eks_exec.args
  }
}

provider "helm" {
  kubernetes = {
    host                   = module.stack.cluster_endpoint
    cluster_ca_certificate = base64decode(module.stack.cluster_ca_certificate)
    exec                   = local.eks_exec
  }
}
