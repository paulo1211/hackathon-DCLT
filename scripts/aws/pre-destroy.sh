#!/usr/bin/env bash
# Remove o que o Terraform não conhece antes do destroy: as Applications do ArgoCD, o Ingress e o que o
# AWS Load Balancer Controller criou na AWS (ALB, target groups e security groups), que senão prendem
# a VPC.
#
# Com o controller no ar, ele mesmo apaga o ALB quando o Ingress sai. Sem ele (por exemplo, depois que
# o fim da sessão do AWS Academy desligou os nós), os finalizers nunca são liberados e os namespaces
# ficam em Terminating; nesse caso o script tira os finalizers e apaga os recursos pela AWS CLI.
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
a() { aws --region "$REGION" "$@"; }

unfinalize() {
  local kind="$1"
  k get "$kind" -A -o jsonpath='{range .items[*]}{.metadata.namespace}{" "}{.metadata.name}{"\n"}{end}' 2>/dev/null |
    while read -r ns name; do
      [[ -n "$name" ]] || continue
      k -n "$ns" patch "$kind" "$name" --type=merge -p '{"metadata":{"finalizers":null}}' >/dev/null
    done
}

ready="$(k -n kube-system get deploy aws-load-balancer-controller -o jsonpath='{.status.readyReplicas}' 2>/dev/null || true)"
if [[ "${ready:-0}" -gt 0 ]]; then
  CONTROLLER=1
else
  CONTROLLER=0
  echo "AWS Load Balancer Controller fora do ar: a limpeza segue sem ele." >&2
  # O webhook do controller recusaria qualquer mudança no Ingress e nos TargetGroupBindings.
  k delete validatingwebhookconfiguration aws-load-balancer-webhook --ignore-not-found >/dev/null
  k delete mutatingwebhookconfiguration aws-load-balancer-webhook --ignore-not-found >/dev/null
  # Uma APIService sem pods faz o Kubernetes travar a exclusão de qualquer namespace.
  k get apiservice -o jsonpath='{range .items[?(@.spec.service)]}{.metadata.name}{" "}{.status.conditions[?(@.type=="Available")].status}{"\n"}{end}' |
    awk '$2 == "False" {print $1}' | xargs -r kubectl --kubeconfig "$KCFG" delete apiservice >/dev/null
fi

if k get crd applications.argoproj.io >/dev/null 2>&1; then
  echo "Removendo as Applications do ArgoCD..." >&2
  [[ "$CONTROLLER" == 1 ]] || unfinalize applications.argoproj.io
  # a raiz primeiro, para ela não recriar as filhas
  k -n argocd delete application root --ignore-not-found --wait=false
  k -n argocd delete applications.argoproj.io --all --wait=true --timeout=10m
fi
if [[ "$CONTROLLER" == 0 ]]; then
  unfinalize ingress
  k get crd targetgroupbindings.elbv2.k8s.aws >/dev/null 2>&1 && unfinalize targetgroupbindings.elbv2.k8s.aws
fi
k delete ingress -A --all --ignore-not-found --wait=true --timeout=5m

tagged() {
  a resourcegroupstaggingapi get-resources --resource-type-filters "$1" \
    --tag-filters "Key=elbv2.k8s.aws/cluster,Values=$CLUSTER" \
    --query 'ResourceTagMappingList[].ResourceARN' --output text
}

if [[ "$CONTROLLER" == 0 ]]; then
  for lb in $(tagged elasticloadbalancing:loadbalancer); do
    echo "Apagando o ALB $lb" >&2
    a elbv2 delete-load-balancer --load-balancer-arn "$lb"
    a elbv2 wait load-balancers-deleted --load-balancer-arns "$lb"
  done
fi

echo "Esperando o ALB do cluster sair..." >&2
for _ in $(seq 60); do
  [[ -z "$(tagged elasticloadbalancing:loadbalancer)" ]] && break
  sleep 10
done
if [[ -n "$(tagged elasticloadbalancing:loadbalancer)" ]]; then
  echo "Ainda há ALB do cluster $CLUSTER; confira no console antes do destroy." >&2
  exit 1
fi
echo "Nenhum ALB restante." >&2

# Os listeners demoram alguns segundos para soltar os target groups depois que o ALB sai.
for tg in $(tagged elasticloadbalancing:targetgroup); do
  for _ in $(seq 12); do
    a elbv2 delete-target-group --target-group-arn "$tg" 2>/dev/null && break
    sleep 10
  done
done

# O controller cria security groups próprios, e o security group do cluster ganha regras apontando
# para eles. Sem tirar essas regras, nem o grupo sai, nem a VPC.
for sg in $(tagged ec2:security-group | awk -F/ '{for (i = 1; i <= NF; i++) print $i}' | grep '^sg-'); do
  for ref in $(a ec2 describe-security-groups --filters "Name=ip-permission.group-id,Values=$sg" \
    --query 'SecurityGroups[].GroupId' --output text); do
    mapfile -t rules < <(a ec2 describe-security-group-rules --filters "Name=group-id,Values=$ref" --output json |
      jq -r --arg sg "$sg" '.SecurityGroupRules[] | select(.ReferencedGroupInfo.GroupId == $sg and (.IsEgress | not)) | .SecurityGroupRuleId')
    if [[ ${#rules[@]} -gt 0 ]]; then
      a ec2 revoke-security-group-ingress --group-id "$ref" --security-group-rule-ids "${rules[@]}" >/dev/null
    fi
  done
  echo "Apagando o security group $sg" >&2
  for _ in $(seq 12); do
    a ec2 delete-security-group --group-id "$sg" 2>/dev/null && break
    sleep 10
  done
done
