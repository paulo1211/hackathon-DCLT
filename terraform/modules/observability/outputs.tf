output "namespace" {
  value = kubernetes_namespace_v1.this.metadata[0].name
}

output "grafana_admin_password" {
  value     = random_password.grafana.result
  sensitive = true
}
