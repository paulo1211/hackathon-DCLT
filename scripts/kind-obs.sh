#!/usr/bin/env bash
# Instala a stack de observabilidade no cluster kind (make kind-up antes) e liga a telemetria dos
# serviços. Usa os mesmos charts, versões e values dos Applications do ArgoCD em
# gitops/argocd/primary/observability.yaml; ficam de fora o New Relic e o exportador do
# CloudWatch, que só fazem sentido na AWS.
#
# Variável opcional: ALERT_WEBHOOK_URL (webhook do Discord para o Alertmanager)
set -euo pipefail
cd "$(dirname "$0")/.."

HELM=(go run helm.sh/helm/v3/cmd/helm@v3.22.2)
NS=observability
APPS=gitops/argocd/primary/observability.yaml

# nome|repo|chart|versão|values separados por vírgula, lidos do Application do ArgoCD
charts() {
  python3 - "$APPS" <<'EOF'
import re, sys
for doc in open(sys.argv[1]).read().split("\n---"):
    name = re.search(r"^  name: (\S+)", doc, re.M)
    chart = re.search(r"^\s+chart: (\S+)", doc, re.M)
    if not (name and chart):
        continue
    repo = re.search(r"repoURL: (\S+)\n\s+chart:", doc).group(1)
    version = re.search(r"chart: \S+\n\s+targetRevision: (\S+)", doc).group(1)
    values = re.findall(r"\$values/(\S+)", doc)
    print("|".join([name.group(1), repo, chart.group(1), version, ",".join(values)]))
EOF
}

kubectl create namespace "$NS" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
# o node-exporter precisa de hostNetwork e hostPath
kubectl label namespace "$NS" pod-security.kubernetes.io/enforce=privileged --overwrite >/dev/null

kubectl -n "$NS" create secret generic grafana-admin \
  --from-literal=admin-user=admin --from-literal=admin-password=admin \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null
if ! kubectl -n "$NS" get secret self-healing-token >/dev/null 2>&1; then
  kubectl -n "$NS" create secret generic self-healing-token \
    --from-literal=token="$(head -c 30 /dev/urandom | base64 | tr -dc 'A-Za-z0-9')" >/dev/null
fi
kubectl -n "$NS" create secret generic alertmanager-channel \
  --from-literal=webhook-url="${ALERT_WEBHOOK_URL:-}" \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null

while IFS='|' read -r name repo chart version values; do
  case "$name" in cloudwatch-exporter) continue ;; esac
  args=()
  IFS=',' read -ra files <<<"$values"
  for f in "${files[@]}"; do
    [[ $f == *newrelic* ]] && continue
    args+=(-f "$f")
  done
  if [[ $name == kube-prometheus-stack ]]; then
    # no kind rootless o node-exporter não consegue montar o /proc do host
    args+=(--set nodeExporter.enabled=false)
  fi
  echo "instalando $name ($chart $version)" >&2
  "${HELM[@]}" upgrade --install "$name" "$chart" --repo "$repo" --version "$version" \
    --namespace "$NS" "${args[@]}" --wait --timeout 10m >/dev/null
done < <(charts)

kubectl apply -k gitops/observability/config/overlays/local >/dev/null
kubectl -n "$NS" rollout status deploy/self-healing --timeout=120s >/dev/null

for svc in ngo-service donation-service volunteer-service; do
  kubectl -n solidarytech patch configmap "$svc" --type merge -p '{"data":{"OTEL_SDK_DISABLED":"false"}}' >/dev/null
  kubectl -n solidarytech rollout restart deploy "$svc" >/dev/null
done
for svc in ngo-service donation-service volunteer-service; do
  kubectl -n solidarytech rollout status deploy "$svc" --timeout=180s >/dev/null
done

kubectl -n "$NS" get pods
echo "Grafana: kubectl -n $NS port-forward svc/grafana 3000:80 (usuário admin, senha admin)" >&2
