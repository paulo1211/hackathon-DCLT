# ADR 0006 - Conta AWS própria com modo AWS Academy

Status: aceita (revisada na Fase 3)
Data: 13/12/2026

## Contexto

A primeira versão desta decisão assumia o AWS Academy Learner Lab como único ambiente. Na Fase 3 o
ambiente de teste passou a ser uma conta AWS própria, com cobrança real. O Learner Lab continua sendo uma
opção para quem for reproduzir o projeto, e tem estas limitações:

- não permite criar IAM Roles, policies nem provedores OIDC;
- as credenciais expiram a cada sessão de cerca de 4 horas;
- AWS Budgets e Cost Explorer não ficam disponíveis;
- a SCP da organização nega `s3:GetBucketObjectLockConfiguration`, que o recurso `aws_s3_bucket` do
  provider lê a cada refresh.

## Decisão

- A variável `use_lab_role` do Terraform tem padrão `false`. Nesse modo o código cria as roles do cluster
  e dos nós, uma role por ServiceAccount com EKS Pod Identity (donation-service: só `sqs:SendMessage` na
  fila; volunteer-service: só leitura e escrita na tabela; AWS Load Balancer Controller: a policy oficial)
  e as roles do GitHub Actions via OIDC.
- Com `use_lab_role = true`, cluster e nós usam a LabRole e os pods recebem as credenciais dela pelo IMDS
  do nó (hop limit 2). Flow logs da VPC, orçamento e roles do GitHub ficam desligados, e o CI usa as
  credenciais temporárias que `scripts/aws/academy-session.sh --gh` grava nos secrets do repositório.
- No bootstrap em modo Academy o bucket do state é criado pela AWS CLI e o Terraform gerencia só as
  configurações dele (versionamento, criptografia, bloqueio de acesso público, lifecycle e policy).
- Os serviços não sabem em qual modo estão, porque usam a cadeia padrão de credenciais do SDK.
- O provider AWS recebe `allowed_account_ids`: um `apply` com credenciais de outra conta falha antes de
  criar qualquer recurso.
- Região principal `us-east-1` e secundária `us-west-2`, usada na recuperação de desastre.

## Consequências

O mesmo código roda nos dois tipos de conta. Na conta própria cada pod tem só as permissões de que precisa
e nenhum pod alcança as credenciais do nó, porque o IMDS fica com hop limit 1.

No modo Academy todos os pods de um nó compartilham a LabRole. O risco é aceito por ser um ambiente
acadêmico e é reduzido pelas NetworkPolicies.

Como a conta própria gera custo, o ambiente é criado para os testes e destruído em seguida
(`make tf-destroy`), e o orçamento mensal avisa por e-mail ao passar de 50%, 80% e 100%.
