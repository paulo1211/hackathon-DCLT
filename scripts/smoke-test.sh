#!/usr/bin/env bash
# Fluxo básico contra um ambiente já no ar: cria uma ONG, faz uma doação (repetida com a mesma
# Idempotency-Key) e inscreve um voluntário. Sai com código 1 na primeira falha.
#
# Uso: scripts/smoke-test.sh [url-ngo] [url-donation] [url-volunteer]
set -euo pipefail

NGO=${1:-http://localhost:8081}
DONATION=${2:-http://localhost:8082}
VOLUNTEER=${3:-http://localhost:8083}
RUN=$(date +%s)-$RANDOM

fail() { echo "FALHA: $*" >&2; exit 1; }

# request MÉTODO URL [corpo] [header extra] -> imprime "status corpo"
request() {
  local args=(-s -o /dev/stdout -w ' %{http_code}' -X "$1" "$2" -H 'Content-Type: application/json')
  [[ -n "${3:-}" ]] && args+=(-d "$3")
  [[ -n "${4:-}" ]] && args+=(-H "$4")
  curl --max-time 10 "${args[@]}"
}

expect() { # expect STATUS_ESPERADO DESCRIÇÃO RESPOSTA
  local status=${3##* }
  [[ "$status" == "$1" ]] || fail "$2: esperado HTTP $1, recebido $status (${3% *})"
  echo "ok  $2"
}

# logo depois do compose up os serviços ainda podem estar subindo; pelo ALB as
# rotas de health não são expostas (SMOKE_SKIP_READY=1)
[[ "${SMOKE_SKIP_READY:-}" == 1 ]] || for url in "$NGO" "$DONATION" "$VOLUNTEER"; do
  for _ in $(seq 60); do
    [[ "$(request GET "$url/health/ready" 2>/dev/null)" == *" 200" ]] && break
    sleep 1
  done
  expect 200 "ready $url" "$(request GET "$url/health/ready")"
done

resp=$(request POST "$NGO/ngos" "{\"name\":\"ONG Smoke $RUN\",\"email\":\"smoke-$RUN@ong.org\",\"cause\":\"Educação\",\"city\":\"São Paulo\"}")
expect 201 "cria ONG" "$resp"
ngo_id=$(sed -E 's/.*"id": ?([0-9]+).*/\1/' <<<"${resp% *}")

body="{\"ngo_id\":$ngo_id,\"amount\":25.50,\"donor_name\":\"Smoke $RUN\"}"
expect 201 "cria doação" "$(request POST "$DONATION/donations" "$body" "Idempotency-Key: smoke-$RUN")"
expect 200 "repete a doação com a mesma chave" "$(request POST "$DONATION/donations" "$body" "Idempotency-Key: smoke-$RUN")"

expect 201 "inscreve voluntário" "$(request POST "$VOLUNTEER/volunteers" "{\"name\":\"Ana\",\"email\":\"ana-$RUN@mail.com\",\"ngo_id\":$ngo_id}")"
resp=$(request GET "$VOLUNTEER/volunteers/$ngo_id")
expect 200 "lista voluntários da ONG" "$resp"
grep -q "ana-$RUN@mail.com" <<<"$resp" || fail "voluntário não aparece na listagem"

expect 200 "lista doações" "$(request GET "$DONATION/donations?limit=5")"
echo "smoke test concluído (ngo_id=$ngo_id)"
