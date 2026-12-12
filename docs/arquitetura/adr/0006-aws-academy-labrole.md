# ADR 0006 - AWS Academy com LabRole

Status: aceita
Data: 12/12/2026

## Contexto

O ambiente disponível para o projeto é o AWS Academy Learner Lab, com estas limitações:

- não permite criar IAM Roles nem policies;
- as credenciais expiram a cada sessão de cerca de 4 horas;
- só algumas regiões estão liberadas, entre elas `us-east-1` e `us-west-2`.

## Decisão

- O Terraform terá a variável `use_lab_role`, com padrão `true`. Nesse modo o cluster EKS e os nós usam
  a LabRole que já existe na conta, e os pods acessam SQS e DynamoDB pela role do nó.
- Com `use_lab_role = false`, o mesmo código cria roles próprias e usa IRSA, com uma role por
  ServiceAccount. É o que se usaria numa conta de produção.
- Os serviços não sabem em qual modo estão rodando, porque usam apenas a cadeia padrão de credenciais
  do SDK.
- Região principal `us-east-1` e secundária `us-west-2`, usada para recuperação de desastre.

## Consequências

O projeto roda no Academy sem mudança no código das aplicações.

No modo LabRole, todos os pods de um nó têm as mesmas permissões. Esse risco é aceito por ser um
ambiente acadêmico, e é reduzido com NetworkPolicy e com o mínimo de recursos na conta. Serviços que o
Academy bloqueia, como AWS Budgets, ficam declarados no Terraform com criação condicional e são
evidenciados pelo `terraform plan`.
