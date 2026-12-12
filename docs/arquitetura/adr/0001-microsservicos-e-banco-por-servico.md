# ADR 0001 - Microsserviços com banco por serviço

Status: aceita
Data: 12/12/2026

## Contexto

A plataforma tem três domínios com comportamentos bem diferentes. O cadastro de ONGs tem pouco volume.
As doações são o caminho crítico e sofrem picos quando a SolidaryTech aparece na mídia. A inscrição de
voluntários é consultada com frequência por ONG. O código base já vem separado em três serviços, em Go e
Python.

## Decisão

Manter os três serviços independentes, cada um com o seu armazenamento: `ngo_db` e `donation_db` no
PostgreSQL e a tabela `SolidaryTechVolunteers` no DynamoDB. Nenhum serviço acessa o banco de outro, e a
comunicação assíncrona é feita por eventos no SQS.

## Consequências

O donation-service pode escalar e ser implantado sozinho, e um problema no cadastro de ONGs não
interrompe as doações. Também fica possível ter um SLO mais rígido só para as doações.

Por outro lado, não existe chave estrangeira entre `donations.ngo_id` e `ngos.id`. Aceitamos essa
consistência eventual. Se o negócio exigir, a existência da ONG pode ser validada com uma chamada ao
ngo-service. Também passa a haver mais componentes para operar, o que é tratado com automação (Terraform
e GitOps) e observabilidade nas fases seguintes.
