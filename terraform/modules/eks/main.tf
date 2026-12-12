data "aws_caller_identity" "current" {}

data "aws_partition" "current" {}

locals {
  lab_role_arn     = "arn:${data.aws_partition.current.partition}:iam::${data.aws_caller_identity.current.account_id}:role/${var.lab_role_name}"
  cluster_role_arn = var.use_lab_role ? local.lab_role_arn : aws_iam_role.cluster[0].arn
  node_role_arn    = var.use_lab_role ? local.lab_role_arn : aws_iam_role.node[0].arn

  # A access entry precisa da role, não da sessão (assumed-role/NOME/SESSAO);
  # assim o acesso continua valendo nas próximas sessões do mesmo usuário.
  caller_principal_arn = replace(
    data.aws_caller_identity.current.arn,
    "/^arn:([^:]+):sts::(\\d+):assumed-role\\/([^\\/]+)\\/.*$/",
    "arn:$1:iam::$2:role/$3"
  )
  admin_principal_arns = toset(concat([local.caller_principal_arn], var.extra_admin_principal_arns))
}

resource "aws_iam_role" "cluster" {
  count = var.use_lab_role ? 0 : 1
  name  = "${var.name}-cluster"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "eks.amazonaws.com" }
      Action    = ["sts:AssumeRole", "sts:TagSession"]
    }]
  })
}

resource "aws_iam_role_policy_attachment" "cluster" {
  count      = var.use_lab_role ? 0 : 1
  role       = aws_iam_role.cluster[0].name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/AmazonEKSClusterPolicy"
}

resource "aws_iam_role" "node" {
  count = var.use_lab_role ? 0 : 1
  name  = "${var.name}-node"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "node" {
  for_each = var.use_lab_role ? toset([]) : toset([
    "AmazonEKSWorkerNodePolicy",
    "AmazonEKS_CNI_Policy",
    "AmazonEC2ContainerRegistryReadOnly",
  ])

  role       = aws_iam_role.node[0].name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/${each.key}"
}

resource "aws_kms_key" "secrets" {
  description             = "Criptografia dos Secrets do Kubernetes no cluster ${var.name}"
  deletion_window_in_days = 7
  enable_key_rotation     = true
}

resource "aws_kms_alias" "secrets" {
  name          = "alias/${var.name}-eks-secrets"
  target_key_id = aws_kms_key.secrets.key_id
}

resource "aws_cloudwatch_log_group" "cluster" {
  name              = "/aws/eks/${var.name}/cluster"
  retention_in_days = var.log_retention_days
}

# Endpoint público de propósito: o Terraform e o CI falam com a API de fora da
# VPC. O acesso continua exigindo IAM com access entry, e public_access_cidrs
# restringe a origem (ver ADR 0010).
#trivy:ignore:AWS-0040
#trivy:ignore:AWS-0041
resource "aws_eks_cluster" "this" {
  name                      = var.name
  role_arn                  = local.cluster_role_arn
  version                   = var.kubernetes_version
  enabled_cluster_log_types = var.control_plane_log_types

  vpc_config {
    subnet_ids              = var.private_subnet_ids
    endpoint_private_access = true
    endpoint_public_access  = true
    public_access_cidrs     = var.public_access_cidrs
  }

  access_config {
    authentication_mode                         = "API"
    bootstrap_cluster_creator_admin_permissions = false
  }

  encryption_config {
    resources = ["secrets"]
    provider {
      key_arn = aws_kms_key.secrets.arn
    }
  }

  depends_on = [
    aws_iam_role_policy_attachment.cluster,
    aws_cloudwatch_log_group.cluster,
  ]
}

resource "aws_eks_access_entry" "admin" {
  for_each = local.admin_principal_arns

  cluster_name  = aws_eks_cluster.this.name
  principal_arn = each.value
  type          = "STANDARD"
}

resource "aws_eks_access_policy_association" "admin" {
  for_each = aws_eks_access_entry.admin

  cluster_name  = aws_eks_cluster.this.name
  principal_arn = each.value.principal_arn
  policy_arn    = "arn:${data.aws_partition.current.partition}:eks::aws:cluster-access-policy/AmazonEKSClusterAdminPolicy"

  access_scope {
    type = "cluster"
  }
}

# IMDSv2 obrigatório. Com hop limit 1 os pods não alcançam as credenciais do
# nó; no modo Academy é preciso 2, porque lá os pods usam a LabRole do nó.
resource "aws_launch_template" "nodes" {
  name_prefix = "${var.name}-nodes-"

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = var.use_lab_role ? 2 : 1
  }

  block_device_mappings {
    device_name = "/dev/xvda"
    ebs {
      volume_size           = var.node_disk_size_gb
      volume_type           = "gp3"
      encrypted             = true
      delete_on_termination = true
    }
  }

  # default_tags do provider não chegam às instâncias e volumes criados pelo node group
  dynamic "tag_specifications" {
    for_each = ["instance", "volume", "network-interface"]
    content {
      resource_type = tag_specifications.value
      tags          = data.aws_default_tags.current.tags
    }
  }
}

data "aws_default_tags" "current" {}

resource "aws_eks_node_group" "default" {
  cluster_name    = aws_eks_cluster.this.name
  node_group_name = "default"
  node_role_arn   = local.node_role_arn
  subnet_ids      = var.private_subnet_ids
  instance_types  = var.node_instance_types
  capacity_type   = var.node_capacity_type
  ami_type        = "AL2023_x86_64_STANDARD"

  scaling_config {
    min_size     = var.node_min_size
    desired_size = var.node_desired_size
    max_size     = var.node_max_size
  }

  update_config {
    max_unavailable = 1
  }

  launch_template {
    id      = aws_launch_template.nodes.id
    version = aws_launch_template.nodes.latest_version
  }

  depends_on = [aws_iam_role_policy_attachment.node]

  lifecycle {
    ignore_changes = [scaling_config[0].desired_size]
  }
}

# vpc-cni com enableNetworkPolicy: sem isso as NetworkPolicies são aceitas
# pela API mas não bloqueiam nada.
resource "aws_eks_addon" "this" {
  for_each = {
    vpc-cni                = jsonencode({ enableNetworkPolicy = "true" })
    kube-proxy             = null
    coredns                = null
    metrics-server         = null
    eks-pod-identity-agent = null
  }

  cluster_name                = aws_eks_cluster.this.name
  addon_name                  = each.key
  configuration_values        = each.value
  resolve_conflicts_on_create = "OVERWRITE"
  resolve_conflicts_on_update = "OVERWRITE"

  depends_on = [aws_eks_node_group.default]
}

resource "aws_iam_role" "pod" {
  for_each = var.use_lab_role ? {} : var.pod_identities
  name     = "${var.name}-${each.key}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "pods.eks.amazonaws.com" }
      Action    = ["sts:AssumeRole", "sts:TagSession"]
    }]
  })
}

resource "aws_iam_role_policy" "pod" {
  for_each = aws_iam_role.pod
  name     = "workload"
  role     = each.value.id
  policy   = var.pod_identities[each.key].policy_json
}

resource "aws_eks_pod_identity_association" "this" {
  for_each = aws_iam_role.pod

  cluster_name    = aws_eks_cluster.this.name
  namespace       = var.pod_identities[each.key].namespace
  service_account = var.pod_identities[each.key].service_account
  role_arn        = each.value.arn
}
