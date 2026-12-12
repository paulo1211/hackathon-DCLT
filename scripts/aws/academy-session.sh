#!/usr/bin/env bash
# Prepara uma sessão do AWS Academy (Learner Lab) depois do "Start Lab".
#
# Lê o bloco de "AWS Details > AWS CLI: Show" (área de transferência ou stdin),
# grava as chaves em .academy/ (fora do Git), gera .academy/env para o terminal
# e, com --gh, atualiza os secrets do GitHub usados pelo CI no modo Academy.
#
#   scripts/aws/academy-session.sh          # lê da área de transferência
#   wl-paste | scripts/aws/academy-session.sh -
#   scripts/aws/academy-session.sh --gh     # também atualiza os secrets do repositório
#   source .academy/env
set -euo pipefail

REGION="${AWS_REGION:-us-east-1}"
READ_STDIN=false
UPDATE_GH=false
for arg in "$@"; do
  case "$arg" in
    -) READ_STDIN=true ;;
    --gh) UPDATE_GH=true ;;
    -h | --help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "argumento desconhecido: $arg" >&2; exit 2 ;;
  esac
done

ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
DIR="$ROOT/.academy"

read_clipboard() {
  if command -v wl-paste >/dev/null && [[ -n "${WAYLAND_DISPLAY:-}" ]]; then
    wl-paste --no-newline
  elif command -v xclip >/dev/null; then
    xclip -selection clipboard -o
  else
    return 1
  fi
}

if $READ_STDIN || [[ ! -t 0 ]]; then
  RAW="$(cat)"
elif ! RAW="$(read_clipboard 2>/dev/null)" || [[ -z "$RAW" ]]; then
  echo "Cole o bloco de credenciais e tecle Ctrl+D:" >&2
  RAW="$(cat)"
fi

extract() {
  printf '%s\n' "$RAW" | tr -d '\r' | sed -n "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*//p" | head -n1 | tr -d '[:space:]'
}
KEY="$(extract aws_access_key_id)"
SECRET="$(extract aws_secret_access_key)"
TOKEN="$(extract aws_session_token)"
unset RAW
if [[ -z "$KEY" || -z "$SECRET" || -z "$TOKEN" ]]; then
  echo "Bloco incompleto: faltam aws_access_key_id, aws_secret_access_key ou aws_session_token." >&2
  exit 1
fi

umask 077
mkdir -p "$DIR"
cat > "$DIR/credentials" <<CREDS
[academy]
aws_access_key_id = $KEY
aws_secret_access_key = $SECRET
aws_session_token = $TOKEN
CREDS
cat > "$DIR/env" <<ENVFILE
# Gerado por scripts/aws/academy-session.sh. Uso: source .academy/env
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
export AWS_SHARED_CREDENTIALS_FILE="$DIR/credentials"
export AWS_CONFIG_FILE=/dev/null
export AWS_PROFILE=academy
export AWS_REGION=$REGION
ENVFILE

ACCOUNT="$(AWS_SHARED_CREDENTIALS_FILE="$DIR/credentials" AWS_CONFIG_FILE=/dev/null AWS_PROFILE=academy \
  aws sts get-caller-identity --region "$REGION" --query Account --output text)"
echo "Sessão Academy válida na conta $ACCOUNT. Rode: source .academy/env" >&2

if $UPDATE_GH; then
  for pair in "AWS_ACCESS_KEY_ID=$KEY" "AWS_SECRET_ACCESS_KEY=$SECRET" "AWS_SESSION_TOKEN=$TOKEN"; do
    gh secret set "${pair%%=*}" --body "${pair#*=}" >/dev/null
  done
  gh variable set AWS_REGION --body "$REGION" >/dev/null
  gh variable set AWS_ACCOUNT_IDS --body "[\"$ACCOUNT\"]" >/dev/null
  echo "Secrets e variáveis do GitHub atualizados." >&2
fi
