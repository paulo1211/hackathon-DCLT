output "namespace" {
  value = kubernetes_namespace_v1.app.metadata[0].name
}

output "database_secret_arns" {
  value = { for k, s in aws_secretsmanager_secret.db : k => s.arn }
}
