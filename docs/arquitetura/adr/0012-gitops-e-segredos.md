# ADR 0012 - GitOps com ArgoCD e entrega dos segredos

Status: aceita
Data: 12/12/2026

## Contexto

O deploy deve vir do Git, sem `kubectl apply` manual, e nenhum segredo pode ser versionado.

## Decisão

- O Terraform instala o ArgoCD e cria uma Application raiz (app-of-apps) que lê
  `gitops/argocd/<ambiente>`. Ali estão as Applications `platform` e dos três serviços, todas no projeto
  `solidarytech`, que só aceita este repositório e os namespaces `solidarytech` e `argocd`.
- Sync automático com `prune` e `selfHeal`. A `platform` (NetworkPolicies e Ingress) tem sync-wave
  anterior à dos serviços. Em cada serviço, ConfigMap, ServiceAccount e NetworkPolicy ficam na onda -2,
  a migração roda como hook de Sync na onda -1 e o Deployment vem depois.
- O Terraform cria o namespace `solidarytech` com Pod Security Admission `restricted`, os Secrets
  `<serviço>-db` e o ConfigMap `aws-resources` (região, URL da fila e nome da tabela). As senhas são
  geradas pelo Terraform, guardadas também no Secrets Manager e nunca passam pelo Git.
- Usuários e bancos dos serviços são criados por um Job do Terraform num namespace separado, o único
  lugar do cluster que recebe a senha de administrador do RDS.
- O servidor do ArgoCD não tem endereço público; o acesso é por port-forward.

## Consequências

Recriar o ambiente com `terraform apply` deixa o cluster pronto para o ArgoCD sincronizar, sem passo
manual. As senhas ficam no state do Terraform, que está num bucket S3 criptografado com KMS, versionado
e sem acesso público.

Trocar a senha de um serviço exige um novo `apply` e o restart dos pods. Um operador como o External
Secrets eliminaria esse passo, ao custo de mais um componente no cluster.
