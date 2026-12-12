#!/usr/bin/env bash
# Acesso à interface do ArgoCD por port-forward (o servidor não tem endereço público).
#
#   scripts/aws/argocd.sh password   # senha inicial do admin
#   scripts/aws/argocd.sh ui         # https://localhost:8443
#   scripts/aws/argocd.sh status     # estado das Applications
set -euo pipefail

case "${1:-ui}" in
  password)
    kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d
    echo
    ;;
  ui)
    echo "ArgoCD em https://localhost:8443 (usuário admin). Ctrl+C para sair." >&2
    kubectl -n argocd port-forward svc/argocd-server 8443:443
    ;;
  status)
    kubectl -n argocd get applications.argoproj.io \
      -o custom-columns='APP:.metadata.name,SYNC:.status.sync.status,HEALTH:.status.health.status,REVISAO:.status.sync.revision'
    ;;
  *) echo "uso: $0 password|ui|status" >&2; exit 2 ;;
esac
