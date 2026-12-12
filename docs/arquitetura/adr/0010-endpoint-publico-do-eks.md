# ADR 0010 - Endpoint público da API do EKS

Status: aceita
Data: 12/12/2026

## Contexto

O Trivy aponta como crítico um cluster EKS com endpoint público (AWS-0040) e aberto para qualquer origem
(AWS-0041). Deixar só o endpoint privado exigiria uma VPN ou um bastion na VPC para rodar o Terraform,
que instala o ArgoCD e o AWS Load Balancer Controller pela API do Kubernetes, e para operar o cluster.

## Decisão

- Endpoint público e privado ligados. Os nós usam o privado.
- O acesso à API exige identidade IAM com access entry no cluster. O modo de autenticação é `API`, sem
  o ConfigMap `aws-auth` e sem o administrador implícito de quem criou o cluster: as entradas são
  declaradas no Terraform.
- A variável `eks_public_access_cidrs` limita as origens. O padrão é aberto porque os runners do GitHub
  Actions não têm IP fixo; quem opera só de uma rede conhecida deve restringir no `terraform.tfvars`.
- Os dois achados ficam suprimidos no próprio recurso (`#trivy:ignore`), com referência a esta ADR.

## Consequências

Não há custo de VPN ou bastion. A superfície exposta é a API do Kubernetes, protegida por IAM; um
vazamento de credencial com access entry ainda daria acesso ao cluster, o que é tratado com credenciais
de curta duração (OIDC no CI, sessão do Academy) e com o menor número possível de entradas.
