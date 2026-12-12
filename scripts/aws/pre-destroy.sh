#!/usr/bin/env bash
# Remove do cluster o que o Terraform não conhece antes do destroy: as Applications do ArgoCD e, com
# elas, o Ingress. Assim o AWS Load Balancer Controller ainda está vivo para apagar o ALB e os security
# groups dele, que senão prendem a VPC.
#
#   scripts/aws/pre-destroy.sh primary
set -euo pipefail

ENV_NAME="${1:-primary}"
ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
DIR="$ROOT/terraform/envs/$ENV_NAME"

if ! CLUSTER="$(terraform -chdir="$DIR" output -raw cluster_name 2>/dev/null)" || [[ -z "$CLUSTER" ]]; then
  echo "Sem cluster no state de $ENV_NAME; nada a limpar." >&2
  exit 0
fi
REGION="$(terraform -chdir="$DIR" output -raw region)"
KCFG="$(mktemp)"
trap 'rm -f "$KCFG"' EXIT
if ! aws eks update-kubeconfig --kubeconfig "$KCFG" --region "$REGION" --name "$CLUSTER" >/dev/null 2>&1; then
  echo "Cluster $CLUSTER não encontrado; nada a limpar." >&2
  exit 0
fi
k() { kubectl --kubeconfig "$KCFG" "$@"; }

if k get crd applications.argoproj.io >/dev/null 2>&1; then
  echo "Removendo as Applications do ArgoCD..." >&2
  # a raiz primeiro, para ela não recriar as filhas
  k -n argocd delete application root --ignore-not-found --wait=false
  k -n argocd delete applications.argoproj.io --all --wait=true --timeout=10m
fi
k -n solidarytech delete ingress --all --ignore-not-found --wait=true --timeout=5m

echo "Esperando o ALB do cluster sair..." >&2
for _ in $(seq 60); do
  left="$(aws resourcegroupstaggingapi get-resources --region "$REGION" \
    --resource-type-filters elasticloadbalancing:loadbalancer \
    --tag-filters "Key=elbv2.k8s.aws/cluster,Values=$CLUSTER" \
    --query 'length(ResourceTagMappingList)' --output text)"
  [[ "$left" == 0 ]] && { echo "Nenhum ALB restante." >&2; exit 0; }
  sleep 10
done
echo "Ainda há ALB do cluster $CLUSTER; confira no console antes do destroy." >&2
exit 1
