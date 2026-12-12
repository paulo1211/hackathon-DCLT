# SolidaryTech - Hackathon Fase 5

Trabalho do Hackathon da Fase 5 da pós-graduação em DevOps e Arquitetura Cloud (POSTECH/FIAP).

A SolidaryTech conecta ONGs a doadores e voluntários. O repositório tem os três microsserviços da
plataforma e, ao longo das fases, recebe a infraestrutura, os pipelines e a operação em cima deles.
A arquitetura e as decisões tomadas estão em [docs/arquitetura](docs/arquitetura/README.md).

## Microsserviços

| Serviço | Linguagem | Dados | Porta |
|---|---|---|---|
| [ngo-service](ngo-service/) | Python 3.13 (Flask, gunicorn) | PostgreSQL `ngo_db` | 8081 |
| [donation-service](donation-service/) | Go 1.25 | PostgreSQL `donation_db` e SQS | 8082 |
| [volunteer-service](volunteer-service/) | Python 3.13 (Flask, boto3) | DynamoDB | 8083 |

O donation-service é o caminho crítico da plataforma. Em relação ao código base, as principais mudanças
nele foram:

- o evento de doação passou a ser gravado no banco junto com a doação e publicado no SQS por um worker
  (transactional outbox), então uma falha do SQS não perde eventos ([ADR 0002](docs/arquitetura/adr/0002-transactional-outbox-sqs.md));
- o POST aceita o header `Idempotency-Key`, para que um retry do cliente não gere doação duplicada
  ([ADR 0003](docs/arquitetura/adr/0003-idempotencia-doacoes.md));
- health checks separados em `/health/live` e `/health/ready`, graceful shutdown e logs em JSON.

Os contratos de API estão descritos na [documentação de arquitetura](docs/arquitetura/README.md#4-contratos-de-api).

## Estrutura

```text
.
├── ngo-service/          Flask + PostgreSQL
├── donation-service/     Go + PostgreSQL + SQS
├── volunteer-service/    Flask + DynamoDB
├── scripts/verify/       verificação automatizada dos requisitos de cada fase
└── docs/
    ├── arquitetura/      diagramas e ADRs
    └── evidencias/       resultados da verificação
```

## Executando localmente

O `docker-compose.yml` com PostgreSQL e LocalStack entra na Fase 2. Por enquanto, os serviços rodam
direto na máquina.

Pré-requisitos: Python 3.13 (de preferência com [uv](https://docs.astral.sh/uv/)), Go 1.25 ou mais novo,
PostgreSQL 16 com os bancos `ngo_db` e `donation_db` criados e, para SQS/DynamoDB, credenciais AWS ou
LocalStack (`AWS_ENDPOINT_URL=http://localhost:4566`).

1. Copie o `.env.example` de cada serviço para `.env` e ajuste os valores:

   ```bash
   for s in ngo-service donation-service volunteer-service; do cp $s/.env.example $s/.env; done
   ```

   Sem `AWS_SQS_URL`, o donation-service funciona normalmente e só registra os eventos no log.

2. Aplique as migrações (cada arquivo de `db/migrations/` roda uma única vez):

   ```bash
   (cd ngo-service && python migrate.py)
   (cd donation-service && go run . migrate)
   ```

   A tabela do DynamoDB é `SolidaryTechVolunteers`, com partition key `volunteer_id` (String) e o índice
   secundário `ngo_id-index` (partition key `ngo_id`, Number). Na Fase 3 ela passa a ser criada pelo
   Terraform.

3. Suba os serviços, cada um em um terminal:

   ```bash
   cd ngo-service && uv venv && uv pip install -r requirements.txt && .venv/bin/gunicorn -c gunicorn.conf.py app:app
   cd donation-service && go run .
   cd volunteer-service && uv venv && uv pip install -r requirements.txt && .venv/bin/gunicorn -c gunicorn.conf.py app:app
   ```

4. Teste:

   ```bash
   curl -s localhost:8081/ngos
   curl -s -XPOST localhost:8082/donations -H 'Idempotency-Key: pedido-1' \
        -d '{"ngo_id":1,"amount":50.00,"donor_name":"Maria"}'
   curl -s -XPOST localhost:8083/volunteers -H 'Content-Type: application/json' \
        -d '{"name":"Ana","email":"ana@mail.com","ngo_id":1}'
   curl -s localhost:8083/volunteers/1
   ```

## Verificação dos requisitos

Cada fase tem um script que confere os requisitos de forma automatizada e grava o resultado em
[docs/evidencias](docs/evidencias/README.md):

```bash
make verify-quick   # só checagens estáticas, alguns segundos
make verify-fase1   # Fase 1 completa (testes, varredura de dependências e testes ponta a ponta)
make verify         # todas as fases entregues até agora
```

Precisa de `python3`, `go`, `uv` e `docker` ou `podman`. O script sobe e remove sozinho um PostgreSQL
temporário e um emulador de SQS/DynamoDB.

## Testes

```bash
make setup   # cria os ambientes Python
make test    # testes dos três serviços
make lint
```

Os testes de integração com PostgreSQL só rodam quando `TEST_DATABASE_URL` está definida, por exemplo:

```bash
cd donation-service
TEST_DATABASE_URL="postgres://postgres:postgres@localhost:5432/donation_test?sslmode=disable" go test -race -p 1 ./...
```

No volunteer-service o DynamoDB é simulado com o [moto](https://github.com/getmoto/moto).

| Serviço | Testes | Cobertura |
|---|---|---|
| donation-service | 23 | 70% |
| ngo-service | 20 | 93% |
| volunteer-service | 19 | 97% |

## Andamento

| Fase | Tema | Situação |
|---|---|---|
| 1 | Cultura DevOps, cloud e arquitetura | concluída |
| 2 | Containers e Kubernetes | pendente |
| 3 | Terraform, CI/CD, DevSecOps e GitOps | pendente |
| 4 | Observabilidade e APM | pendente |
| 5 | SRE, FinOps, ITSM/AIOps e Disaster Recovery | pendente |

O código base dos serviços veio de [dougls/hackathon-DCLT](https://github.com/dougls/hackathon-DCLT).
