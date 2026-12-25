output "region" {
  value = local.region
}

output "cluster_name" {
  value = module.eks.cluster_name
}

output "cluster_endpoint" {
  value = module.eks.cluster_endpoint
}

output "cluster_ca_certificate" {
  value = module.eks.cluster_ca_certificate
}

output "ecr_registry" {
  value = var.create_ecr ? module.ecr[0].registry : null
}

output "sqs_queue_url" {
  value = module.sqs.queue_url
}

output "sqs_dlq_url" {
  value = module.sqs.dlq_url
}

output "dynamodb_table" {
  value = module.dynamodb.table_name
}

output "rds_address" {
  value = module.rds.address
}

output "github_role_arns" {
  value = var.create_github_oidc && var.create_ecr ? module.github_oidc[0].role_arns : {}
}

output "kubeconfig_command" {
  value = "aws eks update-kubeconfig --region ${local.region} --name ${module.eks.cluster_name} --alias ${module.eks.cluster_name}"
}

output "grafana_admin_password" {
  value     = module.observability.grafana_admin_password
  sensitive = true
}
