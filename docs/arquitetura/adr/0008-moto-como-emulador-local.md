# ADR 0008 - moto como emulador de SQS e DynamoDB no ambiente local

Status: aceita
Data: 12/12/2026

## Contexto

O ambiente local (compose e kind) precisa de SQS e DynamoDB sem depender de uma conta AWS. A opção mais
conhecida é o LocalStack, mas desde março de 2026 as versões novas da imagem exigem um token de conta,
mesmo no plano gratuito.
Isso obrigaria cada pessoa do grupo, e quem for avaliar o projeto, a criar uma conta só para subir o
ambiente.

## Decisão

Usar o servidor do [moto](https://github.com/getmoto/moto) (`motoserver/moto`), que emula os dois serviços
sem cadastro. É a mesma biblioteca que já usamos nos testes do volunteer-service, então o comportamento
é igual nos testes, no compose e no kind.

A fila e a tabela (com o índice `ngo_id-index`) são criadas pelo script `local/aws-init.py`, com a mesma
definição que o Terraform vai aplicar na AWS.

## Consequências

Qualquer pessoa sobe o ambiente com `make compose-up` ou `make kind-up`, sem credenciais. A imagem tem
cerca de 100 MB, menos que a do LocalStack.

O moto não emula tudo da AWS (por exemplo, políticas de IAM não são avaliadas), então permissões e
detalhes de rede só são testados de verdade no ambiente da AWS.
