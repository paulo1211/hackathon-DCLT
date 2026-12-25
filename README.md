# SolidaryTech - Hackathon Fase 5

Trabalho do Hackathon da Fase 5 da pós-graduação em DevOps e Arquitetura Cloud (POSTECH/FIAP).

A SolidaryTech conecta ONGs a doadores e voluntários. O repositório tem os três microsserviços da
plataforma e, ao longo das fases, recebe a infraestrutura, os pipelines e a operação em cima deles.
A arquitetura e as decisões tomadas estão em [docs/arquitetura](docs/arquitetura/README.md).

## Microsserviços

| Serviço | Linguagem | Dados | Porta |
|---|---|---|---|
| [ngo-service](ngo-service/) | Python 3.13 (Flask, gunicorn) | PostgreSQL `ngo_db` | 8081 |
| [donation-service](donation-service/) | Go 1.26 | PostgreSQL `donation_db` e SQS | 8082 |
| [volunteer-service](volunteer-service/) | Python 3.13 (Flask, boto3) | DynamoDB | 8083 |

O donation-service é o caminho crítico da plataforma. Em relação ao código base, as principais mudanças
nele foram:

- o evento de doação passou a ser gravado no banco junto com a doação e publicado no SQS por um worker
  (transactional outbox), então uma falha do SQS não perde eventos ([ADR 0002](docs/arquitetura/adr/0002-transactional-outbox-sqs.md));
- o POST aceita o header `Idempotency-Key`, para que um retry do cliente não gere doação duplicada
  ([ADR 0003](docs/arquitetura/adr/0003-idempotencia-doacoes.md));
- health checks separados em `/health/live` e `/health/ready`, graceful shutdown e logs em JSON.

Os contratos de API estão descritos na [documentação de arquitetura](docs/arquitetura/README.md#4-contratos-de-api).
Traces, métricas, logs, alertas e o self-healing estão em [docs/observabilidade.md](docs/observabilidade.md).

## Estrutura

```text
.
├── ngo-service/          Flask + PostgreSQL
├── donation-service/     Go + PostgreSQL + SQS
├── volunteer-service/    Flask + DynamoDB
├── compose.yaml          ambiente local completo
├── local/                dependências do ambiente local (PostgreSQL, emulador AWS, cluster kind)
├── gitops/
│   ├── apps/             manifestos Kubernetes (Kustomize), um diretório por app
│   ├── argocd/           Applications do ArgoCD por ambiente (app-of-apps)
│   └── observability/    values dos charts, alertas, dashboard e self-healing
├── terraform/
│   ├── bootstrap/        bucket do state
│   ├── modules/          rede, EKS, RDS, SQS, DynamoDB, ECR, orçamento, ArgoCD...
│   ├── stack/            composição dos módulos
│   └── envs/             primary (us-east-1) e dr (us-west-2)
├── .github/workflows/    pipelines dos serviços, Terraform, manifestos e segredos
├── scripts/              smoke test, kind, operação na AWS e verificação dos requisitos
└── docs/
    ├── arquitetura/      diagramas e ADRs
    ├── runbooks/         um runbook por alerta
    └── evidencias/       resultados da verificação
```

## Executando localmente

Pré-requisitos: Docker ou Podman. Para o cluster local, também `kubectl` e Go (o kind roda com `go run`).

### Com compose

Sobe PostgreSQL, um emulador de SQS e DynamoDB ([moto](https://github.com/getmoto/moto)), as migrações e os
três serviços nas portas 8081, 8082 e 8083:

```bash
make compose-up     # docker compose up -d --build (ou podman compose)
make smoke          # cria ONG, doação e voluntário e confere as respostas
make compose-down
```

`make compose-obs-up` sobe o mesmo ambiente com telemetria ligada e o Grafana em
http://localhost:3000 (traces, métricas e logs; detalhes em [docs/observabilidade.md](docs/observabilidade.md)).

Outros atalhos: `make compose-ps`, `make compose-logs S=donation-service` e `make sqs`, que mostra os
eventos que chegaram na fila. O roteiro completo de validação manual está em
[docs/validacao-local.md](docs/validacao-local.md).

Exemplos de chamadas:

```bash
curl -s localhost:8081/ngos
curl -s -XPOST localhost:8082/donations -H 'Idempotency-Key: pedido-1' \
     -d '{"ngo_id":1,"amount":50.00,"donor_name":"Maria"}'
curl -s -XPOST localhost:8083/volunteers -H 'Content-Type: application/json' \
     -d '{"name":"Ana","email":"ana@mail.com","ngo_id":1}'
curl -s localhost:8083/volunteers/1
```

### Num cluster Kubernetes local (kind)

```bash
make kind-up        # gera as imagens, cria o cluster e aplica gitops/apps/*/overlays/local
kubectl -n solidarytech get pods,hpa
make kind-forward    # em outro terminal: serviços em localhost:8081-8083
make kind-obs        # opcional: Prometheus, Grafana, Loki, Tempo, coletor e self-healing
make kind-grafana    # Grafana em localhost:3000 (admin/admin)
make kind-down
```

O cluster tem dois workers em zonas diferentes, metrics-server para o HPA e as dependências no namespace
`solidarytech-deps`. Com Podman sem root, o kind precisa de delegação de cgroups do systemd; o script já
cuida disso com `systemd-run`.

### Sem contêineres

Cada serviço também roda direto na máquina, com Python 3.13 e Go 1.26:

1. Copie o `.env.example` de cada serviço para `.env` e ajuste os valores.
2. Aplique as migrações: `cd ngo-service && python migrate.py` e `cd donation-service && go run . migrate`.
3. Suba os serviços: `.venv/bin/gunicorn -c gunicorn.conf.py app:app` nos serviços Python e `go run .` no
   donation-service.

Sem `AWS_SQS_URL`, o donation-service funciona normalmente e só registra os eventos no log.

## Na AWS

O passo a passo para criar o ambiente, configurar o GitHub Actions, fazer o primeiro deploy e destruir
tudo está em [docs/operacao-aws.md](docs/operacao-aws.md). Resumo:

```bash
export AWS_PROFILE=<profile da conta>   # ou: source .academy/env no AWS Academy
make tf-bootstrap                        # bucket do state, uma vez por conta
make tf-apply                            # rede, EKS, RDS, SQS, DynamoDB, ECR, ArgoCD
make kubeconfig && make argocd-status
make aws-smoke                           # fluxo completo pelo ALB
make tf-destroy
```

## Verificação dos requisitos

Cada fase tem um script que confere os requisitos de forma automatizada e grava o resultado em
[docs/evidencias](docs/evidencias/README.md):

```bash
make verify-quick   # só checagens estáticas, alguns segundos
make verify-fase1   # Fase 1: testes, varredura de dependências e testes ponta a ponta
make verify-fase2   # Fase 2: imagens, Trivy, compose e deploy num cluster kind
make verify-fase3   # Fase 3: Terraform, pipelines, GitOps e bloqueios de segurança, sem usar a AWS
make verify-fase3-aws  # Fase 3 com o ambiente no ar: drift, tags, ArgoCD e fluxo pelo ALB
make verify-fase4   # Fase 4: trace, logs, métricas, alerta com o banco fora e self-healing no kind
make verify         # todas as fases entregues até agora
```

Precisa de `python3`, `go`, `uv`, `kubectl` e `docker` ou `podman`. Os scripts sobem e removem sozinhos
tudo o que usam (bancos temporários, compose e um cluster kind próprio).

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
| 2 | Containers e Kubernetes | concluída |
| 3 | Terraform, CI/CD, DevSecOps e GitOps | concluída |
| 4 | Observabilidade e APM | em andamento: código pronto, falta concluir a validação no kind, o New Relic e o teste na AWS |
| 5 | SRE, FinOps, ITSM/AIOps e Disaster Recovery | pendente |

O código base dos serviços veio de [dougls/hackathon-DCLT](https://github.com/dougls/hackathon-DCLT).
