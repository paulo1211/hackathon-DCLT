resource "helm_release" "argocd" {
  name             = "argocd"
  namespace        = "argocd"
  create_namespace = true
  repository       = "https://argoproj.github.io/argo-helm"
  chart            = "argo-cd"
  version          = var.chart_version
  wait             = true
  timeout          = 900

  # Sem LoadBalancer: a interface é acessada por port-forward, então não fica
  # exposta na internet nem gera custo de outro load balancer.
  values = [yamlencode({
    dex = { enabled = false }
    configs = {
      params = { "server.insecure" = false }
      cm = {
        "timeout.reconciliation"             = "120s"
        "exec.enabled"                       = false
        "admin.enabled"                      = true
        "statusbadge.enabled"                = false
        "application.resourceTrackingMethod" = "annotation"
      }
    }
    server = {
      service = { type = "ClusterIP" }
    }
    controller = {
      resources = {
        requests = { cpu = "100m", memory = "256Mi" }
        limits   = { memory = "768Mi" }
      }
    }
    repoServer = {
      resources = {
        requests = { cpu = "50m", memory = "128Mi" }
        limits   = { memory = "512Mi" }
      }
    }
  })]
}

resource "helm_release" "apps" {
  name       = "argocd-apps"
  namespace  = helm_release.argocd.namespace
  repository = "https://argoproj.github.io/argo-helm"
  chart      = "argocd-apps"
  version    = var.apps_chart_version

  values = [yamlencode({
    projects = {
      solidarytech = {
        namespace   = "argocd"
        description = "Aplicações da SolidaryTech"
        sourceRepos = [var.repo_url]
        destinations = [
          { server = "https://kubernetes.default.svc", namespace = "solidarytech" },
          { server = "https://kubernetes.default.svc", namespace = "argocd" },
        ]
        clusterResourceWhitelist   = []
        namespaceResourceBlacklist = [{ group = "", kind = "ResourceQuota" }]
      }
      # charts de terceiros (Prometheus, Loki, Tempo, coletor) precisam de CRDs e ClusterRoles
      observability = {
        namespace   = "argocd"
        description = "Stack de observabilidade"
        sourceRepos = concat([var.repo_url], var.observability_chart_repos)
        destinations = [
          { server = "https://kubernetes.default.svc", namespace = "observability" },
          { server = "https://kubernetes.default.svc", namespace = "kube-system" },
        ]
        clusterResourceWhitelist = [{ group = "*", kind = "*" }]
      }
    }
    applications = {
      root = {
        namespace = "argocd"
        project   = "solidarytech"
        source = {
          repoURL        = var.repo_url
          targetRevision = var.target_revision
          path           = var.apps_path
        }
        destination = {
          server    = "https://kubernetes.default.svc"
          namespace = "argocd"
        }
        syncPolicy = {
          automated = { prune = true, selfHeal = true }
        }
      }
    }
  })]
}
