# Namespace e segredos da stack de observabilidade. Os charts são instalados pelo ArgoCD
# (gitops/argocd/<ambiente>/observability.yaml); aqui fica só o que não pode ir para o Git.
resource "kubernetes_namespace_v1" "this" {
  metadata {
    name = var.namespace
    labels = {
      "app.kubernetes.io/part-of" = "solidarytech"
      # o node-exporter precisa de hostNetwork e hostPath
      "pod-security.kubernetes.io/enforce" = "privileged"
      "pod-security.kubernetes.io/warn"    = "baseline"
    }
  }
}

resource "random_password" "grafana" {
  length  = 24
  special = false
}

resource "kubernetes_secret_v1" "grafana_admin" {
  metadata {
    name      = "grafana-admin"
    namespace = kubernetes_namespace_v1.this.metadata[0].name
  }
  data = {
    admin-user     = "admin"
    admin-password = random_password.grafana.result
  }
}

resource "random_password" "self_healing" {
  length  = 40
  special = false
}

# O Alertmanager envia o token no header Authorization; o self-healing recusa sem ele.
resource "kubernetes_secret_v1" "self_healing_token" {
  metadata {
    name      = "self-healing-token"
    namespace = kubernetes_namespace_v1.this.metadata[0].name
  }
  data = {
    token = random_password.self_healing.result
  }
}

resource "kubernetes_secret_v1" "alert_channel" {
  metadata {
    name      = "alertmanager-channel"
    namespace = kubernetes_namespace_v1.this.metadata[0].name
  }
  data = {
    webhook-url = var.alert_webhook_url
  }
}

resource "kubernetes_secret_v1" "newrelic" {
  count = var.newrelic_license_key == "" ? 0 : 1
  metadata {
    name      = "newrelic-license"
    namespace = kubernetes_namespace_v1.this.metadata[0].name
  }
  data = {
    license-key = var.newrelic_license_key
  }
}
