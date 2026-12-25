module "stack" {
  source = "../../stack"

  environment             = "primary"
  vpc_cidr                = "10.20.0.0/16"
  kubernetes_version      = var.kubernetes_version
  use_lab_role            = var.use_lab_role
  node_instance_types     = var.node_instance_types
  node_capacity_type      = var.node_capacity_type
  node_min_size           = 2
  node_desired_size       = 2
  node_max_size           = 4
  eks_public_access_cidrs = var.eks_public_access_cidrs
  eks_extra_admin_arns    = var.eks_extra_admin_arns
  ephemeral               = var.ephemeral
  ecr_replication_regions = var.dr_region == "" ? [] : [var.dr_region]

  github_repository           = var.github_repository
  create_github_oidc          = !var.use_lab_role
  create_github_oidc_provider = var.create_github_oidc_provider
  state_bucket                = var.state_bucket

  budget_monthly_usd = var.budget_monthly_usd
  budget_emails      = var.use_lab_role ? [] : var.budget_emails

  gitops_repo_url = "https://github.com/${var.github_repository}.git"

  alert_webhook_url    = var.alert_webhook_url
  newrelic_license_key = var.newrelic_license_key
}
