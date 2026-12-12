#!/usr/bin/env bash
# Roda o Terraform de um ambiente depois de conferir em qual conta AWS as
# credenciais atuais vão agir.
#
#   scripts/aws/tf.sh bootstrap apply
#   scripts/aws/tf.sh primary plan
#   scripts/aws/tf.sh dr destroy
#
# A conta precisa estar em allowed_account_ids do terraform.tfvars do ambiente;
# o provider AWS recusa qualquer outra, este script só falha mais cedo.
set -euo pipefail

ENV_NAME="${1:?ambiente: bootstrap, primary ou dr}"
shift
ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
case "$ENV_NAME" in
  bootstrap) DIR="$ROOT/terraform/bootstrap" ;;
  primary | dr) DIR="$ROOT/terraform/envs/$ENV_NAME" ;;
  *) echo "ambiente desconhecido: $ENV_NAME" >&2; exit 2 ;;
esac

if [[ ! -f "$DIR/terraform.tfvars" ]]; then
  echo "Falta $DIR/terraform.tfvars (copie de terraform.tfvars.example)." >&2
  exit 1
fi

ACCOUNT="$(aws sts get-caller-identity --query Account --output text)"
ARN="$(aws sts get-caller-identity --query Arn --output text)"
ALLOWED="$(sed -n 's/^allowed_account_ids[[:space:]]*=[[:space:]]*//p' "$DIR/terraform.tfvars")"
if [[ "$ALLOWED" != *"\"$ACCOUNT\""* ]]; then
  echo "A conta $ACCOUNT ($ARN) não está em allowed_account_ids: $ALLOWED" >&2
  exit 1
fi
echo "Conta $ACCOUNT, identidade $ARN${AWS_PROFILE:+, profile $AWS_PROFILE}" >&2

if [[ ! -f "$DIR/.terraform/terraform.tfstate" && ! -f "$DIR/.terraform.lock.hcl" ]] || [[ "${TF_REINIT:-}" == 1 ]]; then
  if [[ "$ENV_NAME" == bootstrap ]]; then
    terraform -chdir="$DIR" init -input=false
  elif [[ -f "$DIR/backend.hcl" ]]; then
    terraform -chdir="$DIR" init -input=false -reconfigure -backend-config=backend.hcl
  else
    echo "Falta $DIR/backend.hcl (use o output backend_hcl do bootstrap)." >&2
    exit 1
  fi
fi

terraform -chdir="$DIR" "$@"
