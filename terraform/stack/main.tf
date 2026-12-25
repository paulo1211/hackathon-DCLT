data "aws_region" "current" {}

locals {
  prefix       = "${var.name}-${var.environment}"
  cluster_name = local.prefix
  region       = data.aws_region.current.region
  services     = ["ngo-service", "donation-service", "volunteer-service"]
  queue_name   = "solidary-donations"
  table_name   = "SolidaryTechVolunteers"
}

module "networking" {
  source = "../modules/networking"

  name             = local.prefix
  cidr_block       = var.vpc_cidr
  cluster_name     = local.cluster_name
  enable_flow_logs = !var.use_lab_role
}

module "sqs" {
  source     = "../modules/sqs"
  queue_name = local.queue_name
}

module "dynamodb" {
  source     = "../modules/dynamodb"
  table_name = local.table_name
}

module "ecr" {
  source = "../modules/ecr"
  count  = var.create_ecr ? 1 : 0

  repositories        = { for s in local.services : "${var.name}/${s}" => s }
  force_delete        = var.ephemeral
  replication_regions = var.ecr_replication_regions
}

data "aws_iam_policy_document" "donation" {
  statement {
    actions   = ["sqs:SendMessage", "sqs:GetQueueAttributes"]
    resources = [module.sqs.queue_arn]
  }
}

# leitura das métricas do CloudWatch (SQS, RDS, DynamoDB) para o Prometheus
data "aws_iam_policy_document" "cloudwatch_exporter" {
  statement {
    actions   = ["cloudwatch:GetMetricData", "cloudwatch:GetMetricStatistics", "cloudwatch:ListMetrics", "tag:GetResources"]
    resources = ["*"]
  }
}

data "aws_iam_policy_document" "volunteer" {
  statement {
    actions = [
      "dynamodb:PutItem",
      "dynamodb:GetItem",
      "dynamodb:Query",
      "dynamodb:DescribeTable",
    ]
    resources = [
      module.dynamodb.table_arn,
      "${module.dynamodb.table_arn}/index/*",
    ]
  }
}

module "eks" {
  source = "../modules/eks"

  name                       = local.cluster_name
  kubernetes_version         = var.kubernetes_version
  private_subnet_ids         = module.networking.private_subnet_ids
  use_lab_role               = var.use_lab_role
  public_access_cidrs        = var.eks_public_access_cidrs
  extra_admin_principal_arns = var.eks_extra_admin_arns
  node_instance_types        = var.node_instance_types
  node_capacity_type         = var.node_capacity_type
  node_min_size              = var.node_min_size
  node_desired_size          = var.node_desired_size
  node_max_size              = var.node_max_size

  pod_identities = {
    donation-service = {
      namespace       = "solidarytech"
      service_account = "donation-service"
      policy_json     = data.aws_iam_policy_document.donation.json
    }
    volunteer-service = {
      namespace       = "solidarytech"
      service_account = "volunteer-service"
      policy_json     = data.aws_iam_policy_document.volunteer.json
    }
    cloudwatch-exporter = {
      namespace       = "observability"
      service_account = "cloudwatch-exporter"
      policy_json     = data.aws_iam_policy_document.cloudwatch_exporter.json
    }
    alb-controller = {
      namespace       = "kube-system"
      service_account = "aws-load-balancer-controller"
      policy_json     = file("${path.module}/policies/alb-controller.json")
    }
  }
}

module "rds" {
  source = "../modules/rds"

  name                    = local.prefix
  vpc_id                  = module.networking.vpc_id
  subnet_ids              = module.networking.private_subnet_ids
  allowed_security_groups = { eks-cluster = module.eks.cluster_security_group_id }
  instance_class          = var.rds_instance_class
  multi_az                = var.rds_multi_az
  skip_final_snapshot     = var.ephemeral
}

module "alb_controller" {
  source = "../modules/alb-controller"

  cluster_name = module.eks.cluster_name
  region       = local.region
  vpc_id       = module.networking.vpc_id

  depends_on = [module.eks]
}

module "app_config" {
  source = "../modules/app-config"

  name_prefix        = local.prefix
  region             = local.region
  db_host            = module.rds.address
  db_port            = module.rds.port
  db_master_username = module.rds.master_username
  db_master_password = module.rds.master_password

  databases = {
    ngo-service      = { user = "ngo", database = "ngo_db" }
    donation-service = { user = "donation", database = "donation_db" }
  }

  aws_settings = {
    AWS_SQS_URL        = module.sqs.queue_url
    AWS_DYNAMODB_TABLE = module.dynamodb.table_name
  }

  depends_on = [module.eks]
}

module "observability" {
  source = "../modules/observability"

  alert_webhook_url    = var.alert_webhook_url
  newrelic_license_key = var.newrelic_license_key

  depends_on = [module.eks]
}

module "argocd" {
  source = "../modules/argocd"

  repo_url        = var.gitops_repo_url
  target_revision = var.gitops_revision
  apps_path       = "gitops/argocd/${var.environment}"

  # o controller do ALB precisa estar no ar antes de o Ingress ser sincronizado
  depends_on = [module.alb_controller, module.app_config, module.observability]
}

module "github_oidc" {
  source = "../modules/github-oidc"
  count  = var.create_github_oidc && var.create_ecr ? 1 : 0

  name                 = var.name
  github_repository    = var.github_repository
  create_oidc_provider = var.create_github_oidc_provider
  ecr_repository_arns  = module.ecr[0].repository_arns
  state_bucket_arn     = "arn:aws:s3:::${var.state_bucket}"
}

module "budgets" {
  source = "../modules/budgets"
  count  = length(var.budget_emails) > 0 ? 1 : 0

  name                          = "${local.prefix}-monthly"
  monthly_limit_usd             = var.budget_monthly_usd
  notification_emails           = var.budget_emails
  activate_cost_allocation_tags = var.activate_cost_allocation_tags
  cost_filter_tag               = { key = "Project", value = "SolidaryTech" }
}
