# Arquitetura da SolidaryTech

Visão geral da plataforma, o fluxo de uma doação e os contratos de API. As decisões de arquitetura
ficam registradas como ADRs na pasta [adr](adr/).

## 1. Contexto

```mermaid
flowchart LR
    doador([Doador]) -->|faz doações| st[SolidaryTech]
    voluntario([Voluntário]) -->|inscreve-se em ONGs| st
    ong([ONG parceira]) -->|cadastro, doações e voluntários| st
    st -->|evento DonationCreated| consumidores[[Consumidores assíncronos]]
```

## 2. Contêineres

```mermaid
flowchart TB
    web([Web / Mobile]) --> lb[Ingress / Load Balancer]

    subgraph eks[EKS - namespace solidarytech]
        ngo[ngo-service<br/>Python / Flask]
        don[donation-service<br/>Go]
        vol[volunteer-service<br/>Python / Flask]
    end

    lb -->|/ngos| ngo
    lb -->|/donations| don
    lb -->|/volunteers| vol

    ngo --> rds_ngo[(PostgreSQL<br/>ngo_db)]
    don --> rds_don[(PostgreSQL<br/>donation_db)]
    don -->|worker do outbox| sqs[[SQS solidary-donations]]
    vol --> ddb[(DynamoDB<br/>SolidaryTechVolunteers)]
```

| Serviço | Responsabilidade | Dados | Porta |
|---|---|---|---|
| ngo-service | Cadastro e consulta de ONGs | PostgreSQL `ngo_db` | 8081 |
| donation-service | Registro de doações e publicação do evento `DonationCreated` | PostgreSQL `donation_db` e SQS | 8082 |
| volunteer-service | Inscrição de voluntários nas ONGs | DynamoDB | 8083 |

Cada serviço tem o próprio banco e nenhum lê o banco de outro. A comunicação assíncrona é feita por
eventos no SQS. O donation-service é tratado como o componente mais crítico: as doações não podem parar
mesmo que o cadastro de ONGs ou de voluntários esteja fora.

## 3. Fluxo de uma doação

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente
    participant D as donation-service
    participant DB as PostgreSQL
    participant W as Worker do outbox
    participant Q as SQS

    C->>D: POST /donations (Idempotency-Key: abc)
    D->>D: valida o payload
    D->>DB: BEGIN
    D->>DB: INSERT donations ... ON CONFLICT (idempotency_key) DO NOTHING
    alt chave já usada
        D->>DB: SELECT da doação original
        D-->>C: 200 com a doação original
    else doação nova
        D->>DB: INSERT donation_outbox
        D->>DB: COMMIT
        D-->>C: 201 Created
    end

    loop a cada OUTBOX_POLL_INTERVAL
        W->>DB: reserva um lote (FOR UPDATE SKIP LOCKED)
        W->>Q: SendMessage
        alt sucesso
            W->>DB: marca published_at
        else falha
            W->>DB: incrementa attempts e agenda nova tentativa
        end
    end
```

Como a doação e o evento entram na mesma transação, o evento só se perde se o próprio banco se perder.
Com o SQS fora, a API continua aceitando doações e os eventos ficam pendentes até a fila voltar.

A entrega é at-least-once: se o worker cair depois de publicar e antes de marcar o evento, ele é
publicado de novo. Por isso cada mensagem leva o atributo `event_id`, que os consumidores usam para
descartar repetições. Várias réplicas podem rodar o worker ao mesmo tempo, porque o `SKIP LOCKED` e o
lease de 30 segundos impedem que duas peguem o mesmo evento.

## 4. Contratos de API

Os três serviços expõem:

| Endpoint | Uso | Resposta |
|---|---|---|
| `GET /health/live` | liveness probe; não consulta dependências | 200 |
| `GET /health/ready` | readiness probe; verifica banco ou DynamoDB e retorna 503 durante o shutdown | 200 ou 503 |
| `GET /health` | mantido por compatibilidade com o código original, igual ao live | 200 |

Erros sempre voltam em JSON no formato `{"error": "..."}`. Em erro de validação, o campo `fields` traz a
mensagem de cada campo inválido. Erros internos retornam só `{"error": "Erro interno"}`, sem detalhes.

### donation-service

| Método | Rota | Descrição |
|---|---|---|
| POST | `/donations` | Body `{"ngo_id", "amount", "donor_name"}`. `ngo_id` inteiro positivo, `amount` maior que zero com até duas casas decimais, `donor_name` com até 100 caracteres. Header opcional `Idempotency-Key` (até 128 caracteres ASCII). Retorna 201 na criação, 200 quando a requisição é uma repetição, 400 para dados inválidos e 409 se a mesma chave vier com outro payload |
| GET | `/donations?limit=50&before_id=` | Lista as doações mais recentes primeiro, com `limit` de no máximo 100. O header `X-Next-Before-Id` informa o cursor da próxima página |

### ngo-service

| Método | Rota | Descrição |
|---|---|---|
| POST | `/ngos` | Body `{"name", "email", "cause", "city"}`, com os tamanhos máximos das colunas do banco. O e-mail é validado e gravado em minúsculas. Retorna 201, 400 ou 409 (e-mail já cadastrado) |
| GET | `/ngos?limit=50&offset=0` | Lista paginada, `limit` de no máximo 100 |
| GET | `/ngos/{id}` | Detalhe da ONG ou 404 |

### volunteer-service

| Método | Rota | Descrição |
|---|---|---|
| POST | `/volunteers` | Body `{"name", "email", "ngo_id"}`. `ngo_id` pode ser número ou texto numérico. Retorna 201, 400 ou 409 (e-mail já inscrito nessa ONG) |
| GET | `/volunteers/{ngo_id}?limit=50&page_token=` | Voluntários da ONG, consultados pelo índice `ngo_id-index`. O header `X-Next-Page-Token` traz o token da próxima página |

## 5. Aspectos operacionais

- **Configuração:** só por variáveis de ambiente; cada serviço tem um `.env.example`.
- **Logs:** JSON no stdout, com o nome do serviço, rota, status e duração de cada requisição. As chamadas
  dos probes não são logadas.
- **Shutdown:**
  - no Go, ao receber SIGTERM o readiness passa a responder 503, o servidor termina as requisições em
    andamento e o worker conclui o lote atual;
  - nos serviços Python, isso fica a cargo do `graceful_timeout` do gunicorn.
- **Banco indisponível na subida:** o processo não morre:
  - o Go tenta reconectar com backoff;
  - no Python, o pool de conexões só é criado no primeiro uso.

  Enquanto o banco não volta, o readiness responde 503.
- **Migrações:** ficam em `db/migrations` e são aplicadas uma vez cada, controladas pela tabela
  `schema_migrations` e por um advisory lock. Comandos: `donation-service migrate` e `python migrate.py`.
- **Imagens:**
  - build multi-stage;
  - o donation-service usa distroless (17 MB, sem shell) e os serviços Python usam `python:3.13-slim` sem o
    pip;
  - todas rodam com usuário sem privilégios;
  - a varredura do Trivy não aponta vulnerabilidades HIGH ou CRITICAL com correção disponível.
- **Kubernetes:** os manifestos ficam em `gitops/apps/<app>/{base,overlays}`. As regras de segurança,
  rede e disponibilidade estão na [ADR 0009](adr/0009-kustomize-e-padroes-kubernetes.md).
- **Credenciais AWS:** os SDKs usam a cadeia padrão de credenciais. No EKS cada serviço recebe uma role
  própria pela Pod Identity (ou a LabRole do nó no modo AWS Academy). Não há credencial no código nem nos
  manifestos.
- **Infraestrutura:** Terraform em `terraform/`, com um stack comum (`terraform/stack`) aplicado nos
  ambientes `envs/primary` (us-east-1) e `envs/dr` (us-west-2). O state fica num bucket S3 criado por
  `terraform/bootstrap`.
- **Entrega:** GitHub Actions testa, analisa, publica a imagem no ECR e grava a nova tag no overlay de
  produção; o ArgoCD aplica a mudança no cluster ([ADR 0011](adr/0011-pipeline-devsecops.md) e
  [ADR 0012](adr/0012-gitops-e-segredos.md)).

## 6. ADRs

| ADR | Decisão |
|---|---|
| [0001](adr/0001-microsservicos-e-banco-por-servico.md) | Microsserviços com banco por serviço |
| [0002](adr/0002-transactional-outbox-sqs.md) | Transactional outbox para publicar eventos no SQS |
| [0003](adr/0003-idempotencia-doacoes.md) | Idempotência das doações com `Idempotency-Key` |
| [0004](adr/0004-gsi-dynamodb-e-deduplicacao.md) | Índice secundário no DynamoDB e deduplicação de voluntários |
| [0005](adr/0005-sem-elasticache.md) | Não provisionar ElastiCache |
| [0006](adr/0006-conta-aws-e-modo-academy.md) | Conta AWS própria com modo AWS Academy |
| [0007](adr/0007-new-relic-como-apm.md) | New Relic como APM |
| [0008](adr/0008-moto-como-emulador-local.md) | moto como emulador de SQS e DynamoDB no ambiente local |
| [0009](adr/0009-kustomize-e-padroes-kubernetes.md) | Kustomize e padrões dos manifestos Kubernetes |
| [0010](adr/0010-endpoint-publico-do-eks.md) | Endpoint público da API do EKS |
| [0011](adr/0011-pipeline-devsecops.md) | Pipeline de CI/CD e DevSecOps |
| [0012](adr/0012-gitops-e-segredos.md) | GitOps com ArgoCD e entrega dos segredos |
| [0013](adr/0013-observabilidade-e-resposta-a-incidentes.md) | Observabilidade e resposta automática a incidentes |
