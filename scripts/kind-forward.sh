#!/usr/bin/env bash
# Expõe os serviços do cluster kind nas mesmas portas do compose (8081, 8082 e 8083).
# Fica rodando até Ctrl+C.
set -euo pipefail
pids=()
trap 'kill "${pids[@]}" 2>/dev/null' EXIT INT TERM
for pair in ngo-service:8081 donation-service:8082 volunteer-service:8083; do
  kubectl -n solidarytech port-forward "svc/${pair%%:*}" "${pair##*:}:80" >/dev/null &
  pids+=($!)
done
echo "ngo-service em localhost:8081, donation-service em :8082, volunteer-service em :8083 (Ctrl+C encerra)"
wait
