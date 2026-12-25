output "cluster_name" {
  value = module.stack.cluster_name
}

output "kubeconfig_command" {
  value = module.stack.kubeconfig_command
}

output "ecr_registry" {
  value = module.stack.ecr_registry
}

output "sqs_queue_url" {
  value = module.stack.sqs_queue_url
}

output "sqs_dlq_url" {
  value = module.stack.sqs_dlq_url
}

output "dynamodb_table" {
  value = module.stack.dynamodb_table
}

output "rds_address" {
  value = module.stack.rds_address
}

output "github_role_arns" {
  value = module.stack.github_role_arns
}

output "region" {
  value = var.region
}

output "grafana_admin_password" {
  value     = module.stack.grafana_admin_password
  sensitive = true
}
