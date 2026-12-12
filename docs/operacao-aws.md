# Operação na AWS

Como criar o ambiente, ligar a pipeline e destruir tudo no fim. O ambiente custa por hora enquanto
estiver no ar (EKS, nós, NAT Gateway, RDS e ALB somam cerca de US$ 0,27/h em us-east-1), então a ideia é
criar para testar e destruir em seguida.

## Pré-requisitos

- Terraform 1.10 ou mais novo, AWS CLI v2, kubectl e `gh` autenticado no repositório.
- Credenciais da conta no terminal:
  - conta própria: `export AWS_PROFILE=<profile>`;
  - AWS Academy: `scripts/aws/academy-session.sh` depois do "Start Lab", e `source .academy/env`.

Confira a conta antes de qualquer coisa:

```bash
aws sts get-caller-identity
```

## 1. Bucket do state (uma vez por conta)

```bash
cp terraform/bootstrap/terraform.tfvars.example terraform/bootstrap/terraform.tfvars
# edite allowed_account_ids com o ID da conta
make tf-bootstrap
terraform -chdir=terraform/bootstrap output -raw backend_hcl > terraform/envs/primary/backend.hcl
```

O `backend.hcl` e o `terraform.tfvars` ficam fora do Git.

## 2. Ambiente principal

```bash
cp terraform/envs/primary/terraform.tfvars.example terraform/envs/primary/terraform.tfvars
# allowed_account_ids, state_bucket e budget_emails; no AWS Academy, use_lab_role = true
make tf-plan
make tf-apply
```

O apply leva de 20 a 25 minutos, a maior parte no EKS e no RDS. Ao final o cluster já tem:

- AWS Load Balancer Controller e metrics-server;
- namespace `solidarytech` com os Secrets dos bancos e o ConfigMap `aws-resources`;
- usuários e bancos `ngo_db` e `donation_db` criados no RDS;
- ArgoCD com a Application raiz apontando para `gitops/argocd/primary`.

Se a conta já tiver o provedor OIDC do GitHub (`token.actions.githubusercontent.com`), use
`create_github_oidc_provider = false` no `terraform.tfvars`.

## 3. GitHub Actions

Com os outputs do apply:

```bash
cd terraform/envs/primary
gh variable set AWS_REGION --body us-east-1
gh variable set AWS_ACCOUNT_IDS --body "[\"$(aws sts get-caller-identity --query Account --output text)\"]"
gh variable set TF_STATE_BUCKET --body "$(sed -n 's/^bucket *= *"\(.*\)"/\1/p' backend.hcl)"
gh variable set AWS_CI_ROLE_ARN --body "$(terraform output -json github_role_arns | jq -r .ci)"
gh variable set AWS_PLAN_ROLE_ARN --body "$(terraform output -json github_role_arns | jq -r .plan)"
gh variable set AWS_APPLY_ROLE_ARN --body "$(terraform output -json github_role_arns | jq -r .apply)"
```

Opcionais:

- secret `ALERT_WEBHOOK_URL` com um webhook do Discord ou do Slack, para avisar falhas de pipeline;
- secret `BUDGET_EMAILS` (ex.: `["financeiro@exemplo.org"]`), usado pelo plan e pelo apply no CI;
- environment `production` em Settings > Environments, com revisores obrigatórios, para o apply manual.

No AWS Academy não há OIDC: `scripts/aws/academy-session.sh --gh` grava as credenciais temporárias nos
secrets `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` e `AWS_SESSION_TOKEN`, e precisa ser repetido a cada
sessão do lab.

## 4. Primeiro deploy

Os overlays de produção só passam a apontar para o ECR depois que a pipeline publica as imagens.
Rode as três pipelines uma vez:

```bash
for s in ngo-service donation-service volunteer-service; do gh workflow run "$s.yml" --ref main; done
```

Cada uma termina com um commit `deploy(<serviço>): <sha>` no overlay. O ArgoCD percebe o commit em até
dois minutos e faz o rollout. Para acompanhar:

```bash
make kubeconfig
export KUBECONFIG=$PWD/.kube/primary
make argocd-status
make argocd-password && make argocd-ui   # https://localhost:8443, usuário admin
kubectl -n solidarytech get pods,ingress
```

Daí em diante qualquer merge na `main` que mexa num serviço gera imagem nova e deploy, sem `kubectl apply`.

## 5. Validação

```bash
make aws-smoke                 # ONG, doação com Idempotency-Key e voluntário pelo ALB
make verify-fase3-aws          # drift, tags, nós, ArgoCD, imagens e fluxo; grava em docs/evidencias/fase3
aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=SolidaryTech \
  --query 'ResourceTagMappingList[].ResourceARN'
```

## 6. Destruir

```bash
make tf-destroy
```

Antes do `terraform destroy`, o alvo roda `scripts/aws/pre-destroy.sh`, que apaga as Applications do
ArgoCD e o Ingress e espera o AWS Load Balancer Controller remover o ALB. O ALB não está no state do
Terraform e, se ficasse para trás, prenderia a VPC.

O bucket do state continua existindo; ele custa centavos e guarda o histórico. Para removê-lo, esvazie o
bucket e rode `scripts/aws/tf.sh bootstrap destroy`.
