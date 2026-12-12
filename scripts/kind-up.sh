#!/usr/bin/env bash
# Cria um cluster kind, carrega as imagens locais e aplica o overlay local de cada serviço.
# As imagens precisam existir antes (make images).
#
# Variáveis opcionais: CLUSTER (padrão solidarytech), KUBECONFIG, ENGINE (docker ou podman)
set -euo pipefail
cd "$(dirname "$0")/.."

CLUSTER=${CLUSTER:-solidarytech}
ENGINE=${ENGINE:-$(command -v docker >/dev/null 2>&1 && echo docker || echo podman)}
KIND=(go run sigs.k8s.io/kind@v0.33.0)
SERVICES=(ngo-service donation-service volunteer-service)
[[ $ENGINE == podman ]] && export KIND_EXPERIMENTAL_PROVIDER=podman

if ! "${KIND[@]}" get clusters 2>/dev/null | grep -qx "$CLUSTER"; then
  if [[ $ENGINE == podman ]]; then
    # sem root, o kind precisa que o systemd delegue os cgroups
    systemd-run --scope --user -p Delegate=yes -q "${KIND[@]}" create cluster --name "$CLUSTER" --config local/kind.yaml
  else
    "${KIND[@]}" create cluster --name "$CLUSTER" --config local/kind.yaml
  fi
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for svc in "${SERVICES[@]}"; do
  "$ENGINE" save -o "$tmp/$svc.tar" "localhost/solidarytech/$svc:dev" >/dev/null
  "${KIND[@]}" load image-archive "$tmp/$svc.tar" --name "$CLUSTER" >/dev/null
done

kubectl apply -k local/metrics-server >/dev/null
kubectl apply -k local/ >/dev/null
kubectl -n solidarytech-deps wait --for=condition=available deploy --all --timeout=180s
kubectl -n solidarytech-deps wait --for=condition=complete job/aws-init --timeout=180s

kubectl apply -k gitops/apps/platform/overlays/local >/dev/null
for svc in "${SERVICES[@]}"; do
  kubectl apply -k "gitops/apps/$svc/overlays/local" >/dev/null
done
kubectl -n solidarytech wait --for=condition=complete job --all --timeout=240s
kubectl -n solidarytech wait --for=condition=available deploy --all --timeout=240s
kubectl -n solidarytech get pods -o wide
