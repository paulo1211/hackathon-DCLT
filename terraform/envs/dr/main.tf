# Ambiente de recuperação: os mesmos módulos em outra região, menor e sem ECR
# próprio (as imagens chegam por replicação do ambiente principal).
module "stack" {
  source = "../../stack"

  environment             = "dr"
  vpc_cidr                = "10.30.0.0/16"
  kubernetes_version      = var.kubernetes_version
  use_lab_role            = var.use_lab_role
  node_instance_types     = var.node_instance_types
  node_capacity_type      = var.node_capacity_type
  node_min_size           = 1
  node_desired_size       = 2
  node_max_size           = 4
  eks_public_access_cidrs = var.eks_public_access_cidrs
  eks_extra_admin_arns    = var.eks_extra_admin_arns
  ephemeral               = var.ephemeral
  create_ecr              = false

  github_repository  = var.github_repository
  create_github_oidc = false
  state_bucket       = var.state_bucket

  budget_emails = []

  gitops_repo_url = "https://github.com/${var.github_repository}.git"
}
