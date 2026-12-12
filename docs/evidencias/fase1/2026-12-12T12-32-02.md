# Verificação - Fase 1: Cultura DevOps, Cloud e Arquitetura

- **Executado em:** 12/12/2026 12:32:02 (23s)
- **Commit:** `66bf17a + alterações não commitadas`
- **Resultado:** 85/85 aprovados, 0 falhas, 0 avisos

| Resultado | Área | Verificação | Detalhe |
|---|---|---|---|
| ok | Ambiente | [Pré-requisitos] Docker ou Podman disponível | podman |
| ok | Ambiente | [Pré-requisitos] Ambientes Python (uv) prontos |  |
| ok | Repositório | [Estrutura e documentação] Arquivos de higiene do repositório presentes | 6/6 |
| ok | Repositório | [Estrutura e documentação] Nenhum .env versionado no Git | ok |
| ok | Repositório | [Estrutura e documentação] .env é ignorado pelo .gitignore |  |
| ok | Documentação | [Estrutura e documentação] Documento de arquitetura com diagramas (C4 + sequência) | 3 diagramas |
| ok | Documentação | [Estrutura e documentação] ADRs registradas (mínimo 7) | 9 ADRs |
| ok | Documentação | [Estrutura e documentação] Toda ADR tem Status/Contexto/Decisão/Consequências | ok |
| ok | Documentação | [Estrutura e documentação] README com visão geral, execução local, testes e andamento |  |
| ok | Migrações | [Migrações de banco] donation-service: migrações versionadas | 3 arquivos |
| ok | Migrações | [Migrações de banco] donation-service: init.sql manual removido |  |
| ok | Migrações | [Migrações de banco] ngo-service: migrações versionadas | 3 arquivos |
| ok | Migrações | [Migrações de banco] ngo-service: init.sql manual removido |  |
| ok | Migrações | [Migrações de banco] donation-service: constraint amount > 0 |  |
| ok | Migrações | [Migrações de banco] donation-service: tabela de outbox |  |
| ok | Migrações | [Migrações de banco] donation-service: índice único de idempotência |  |
| ok | Migrações | [Migrações de banco] donation-service: índice para consultas por ONG |  |
| ok | Dependências | [Dependências atualizadas] Go >= 1.26 no go.mod | 1.26.0 |
| ok | Dependências | [Dependências atualizadas] aws-sdk-go v1 removido (usa aws-sdk-go-v2) |  |
| ok | Dependências | [Dependências atualizadas] pgx v5 |  |
| ok | Dependências | [Dependências atualizadas] ngo-service: Flask >= 3 e gunicorn >= 23 (CVE-2024-1135/6827) | flask 3.1.3, gunicorn 27.0.1 |
| ok | Dependências | [Dependências atualizadas] volunteer-service: Flask >= 3 e gunicorn >= 23 (CVE-2024-1135/6827) | flask 3.1.3, gunicorn 27.0.1 |
| ok | Qualidade | [Qualidade de código] donation-service: gofmt | ok |
| ok | Qualidade | [Qualidade de código] donation-service: go vet |  |
| ok | ngo | [Qualidade de código] Python: ruff check (inclui regras de segurança S/bandit) | All checks passed! |
| ok | Qualidade | [Qualidade de código] Python: ruff format | 24 files already formatted |
| ok | Dependências | [Vulnerabilidades conhecidas (SCA)] donation-service: govulncheck sem vulnerabilidades alcançáveis | 0 vulnerabilidades |
| ok | Dependências | [Vulnerabilidades conhecidas (SCA)] ngo-service: pip-audit sem vulnerabilidades | 0 vulnerabilidades |
| ok | Dependências | [Vulnerabilidades conhecidas (SCA)] volunteer-service: pip-audit sem vulnerabilidades | 0 vulnerabilidades |
| ok | Ambiente | [Infra de teste] PostgreSQL 16 descartável (podman) | porta 60331 |
| ok | Ambiente | [Infra de teste] Emulador AWS (moto: SQS + DynamoDB com GSI) | http://127.0.0.1:35655 |
| ok | donation | [Infra de teste] donation-service compila |  |
| ok | Testes | [Testes automatizados (unitários + integração)] donation-service: testes passam (com -race) | 23 testes |
| ok | Testes | [Testes automatizados (unitários + integração)] donation-service: testes de integração com PostgreSQL executados (não pulados) | 0 pulados |
| ok | Testes | [Testes automatizados (unitários + integração)] donation-service: cobertura >= 60% | 67.2% |
| ok | Testes | [Testes automatizados (unitários + integração)] ngo-service: testes passam | 20 testes |
| ok | Testes | [Testes automatizados (unitários + integração)] ngo-service: testes de integração com PostgreSQL executados | 0 pulados |
| ok | Testes | [Testes automatizados (unitários + integração)] ngo-service: cobertura >= 80% | 92% |
| ok | Testes | [Testes automatizados (unitários + integração)] volunteer-service: testes passam | 19 testes |
| ok | Testes | [Testes automatizados (unitários + integração)] volunteer-service: cobertura >= 80% | 97% |
| ok | Migrações | [donation-service ponta a ponta] Comando `migrate` aplica as migrações | 3 versões |
| ok | Migrações | [donation-service ponta a ponta] Migrações são idempotentes (2ª execução não reaplica) |  |
| ok | donation | [donation-service ponta a ponta] Serviço sobe e responde /health/live |  |
| ok | Health checks | [donation-service ponta a ponta] /health/ready = 200 com banco disponível |  |
| ok | Health checks | [donation-service ponta a ponta] /health (compatibilidade com o original) = 200 |  |
| ok | donation | [donation-service ponta a ponta] POST /donations válido: 201 com id e status APPROVED | HTTP 201 |
| ok | Idempotência | [donation-service ponta a ponta] Mesma Idempotency-Key: 200, mesma doação, 1 linha no banco | HTTP 200, 1 linha(s), Idempotent-Replayed=true |
| ok | Idempotência | [donation-service ponta a ponta] Mesma chave com payload diferente: 409 | HTTP 409 |
| ok | Validação | [donation-service ponta a ponta] Payloads inválidos: 400 (nunca 500) | 6 casos |
| ok | Paginação | [donation-service ponta a ponta] Paginação por cursor (limit + X-Next-Before-Id) | página 1 [7, 6]: página 2 [5, 4] |
| ok | Paginação | [donation-service ponta a ponta] limit acima do máximo (101): 400 |  |
| ok | Outbox/SQS | [donation-service ponta a ponta] Cada doação gera 1 evento no outbox e o worker o processa | 5 eventos, 0 pendentes |
| ok | Shutdown | [donation-service ponta a ponta] Graceful shutdown no SIGTERM (exit 0 + log de finalização) | exit 0 |
| ok | Logs | [donation-service ponta a ponta] Logs estruturados: 100% das linhas em JSON | 38 linhas JSON |
| ok | Outbox/SQS | [Outbox: resiliência a falha do SQS] Com SQS fora, a doação continua sendo aceita (201) | HTTP 201 |
| ok | Outbox/SQS | [Outbox: resiliência a falha do SQS] Evento fica pendente no outbox com erro registrado e retry agendado | 1 tentativa(s) |
| ok | Outbox/SQS | [Outbox: resiliência a falha do SQS] SQS volta: evento pendente é publicado automaticamente |  |
| ok | Outbox/SQS | [Outbox: resiliência a falha do SQS] Mensagem na fila com o corpo original e atributos event_id/event_type | 1 mensagem(ns) recebida(s) |
| ok | Migrações | [ngo-service ponta a ponta] migrate.py aplica migrações (inclui seed idempotente) |  |
| ok | Migrações | [ngo-service ponta a ponta] 2ª execução não duplica o seed |  |
| ok | ngo | [ngo-service ponta a ponta] gunicorn sobe e /health/ready = 200 |  |
| ok | ngo | [ngo-service ponta a ponta] POST /ngos: 201 com campos normalizados (trim, e-mail minúsculo) | HTTP 201 |
| ok | ngo | [ngo-service ponta a ponta] Datas em ISO 8601 | 2026-12-12T15:32:22.225922+00:00 |
| ok | Validação | [ngo-service ponta a ponta] E-mail duplicado (case-insensitive): 409 | HTTP 409 |
| ok | Validação | [ngo-service ponta a ponta] Payloads inválidos: 400 (nunca 500) | [400, 400, 400] |
| ok | Paginação | [ngo-service ponta a ponta] Paginação limit/offset |  |
| ok | Paginação | [ngo-service ponta a ponta] limit fora do intervalo: 400 |  |
| ok | ngo | [ngo-service ponta a ponta] GET /ngos/{id}: 200 e inexistente: 404 |  |
| ok | ngo | [ngo-service ponta a ponta] Rota/método inexistente: erro JSON |  |
| ok | volunteer | [volunteer-service ponta a ponta (DynamoDB emulado)] gunicorn sobe e /health/ready = 200 (DescribeTable) |  |
| ok | volunteer | [volunteer-service ponta a ponta (DynamoDB emulado)] POST /volunteers: 201 | HTTP 201 |
| ok | Duplicidade | [volunteer-service ponta a ponta (DynamoDB emulado)] Mesmo e-mail na mesma ONG: 409 (PutItem condicional) | HTTP 409 |
| ok | Validação | [volunteer-service ponta a ponta (DynamoDB emulado)] ngo_id inválido: 400 (antes era 500) | {'abc': 400, -1: 400, 0: 400, True: 400} |
| ok | DynamoDB | [volunteer-service ponta a ponta (DynamoDB emulado)] Consulta por ONG via GSI com paginação (page_token) | 3 + 1 itens |
| ok | DynamoDB | [volunteer-service ponta a ponta (DynamoDB emulado)] ngo_id numérico retornado como inteiro (sem Decimal) |  |
| ok | DynamoDB | [volunteer-service ponta a ponta (DynamoDB emulado)] page_token inválido: 400 |  |
| ok | volunteer | [volunteer-service ponta a ponta (DynamoDB emulado)] Graceful shutdown no SIGTERM (exit 0) | exit 0 |
| ok | Logs | [volunteer-service ponta a ponta (DynamoDB emulado)] Logs estruturados: 100% das linhas em JSON (app + gunicorn) | 36 linhas JSON |
| ok | Health checks | [Queda e retorno do banco (readiness e auto-recuperação)] Banco fora: donation /health/ready = 503 |  |
| ok | Health checks | [Queda e retorno do banco (readiness e auto-recuperação)] Banco fora: ngo /health/ready = 503 |  |
| ok | Health checks | [Queda e retorno do banco (readiness e auto-recuperação)] Banco fora: /health/live continua 200 (sem restart desnecessário) | [200, 200] |
| ok | donation | [Queda e retorno do banco (readiness e auto-recuperação)] Banco fora: erro 500 genérico, sem vazar detalhes | HTTP 500 |
| ok | Health checks | [Queda e retorno do banco (readiness e auto-recuperação)] Banco reinicia |  |
| ok | Resiliência | [Queda e retorno do banco (readiness e auto-recuperação)] Banco volta: serviços se recuperam sozinhos (ready = 200, sem restart) |  |
| ok | Resiliência | [Queda e retorno do banco (readiness e auto-recuperação)] Doações voltam a ser aceitas após a recuperação | HTTP 201 |

## Saídas das ferramentas

<details><summary>govulncheck (donation-service)</summary>

```text
No vulnerabilities found.
```

</details>

<details><summary>pip-audit (ngo-service)</summary>

```text
No known vulnerabilities found
```

</details>

<details><summary>pip-audit (volunteer-service)</summary>

```text
No known vulnerabilities found
```

</details>

<details><summary>go test (donation-service)</summary>

```text
=== RUN   TestLoadConfig
--- PASS: TestLoadConfig (0.00s)
=== RUN   TestLoadConfigErrors
=== RUN   TestLoadConfigErrors/sem_DATABASE_URL
=== RUN   TestLoadConfigErrors/SQS_sem_região
=== RUN   TestLoadConfigErrors/inteiro_inválido
=== RUN   TestLoadConfigErrors/duração_inválida
=== RUN   TestLoadConfigErrors/duração_não_positiva
--- PASS: TestLoadConfigErrors (0.00s)
    --- PASS: TestLoadConfigErrors/sem_DATABASE_URL (0.00s)
    --- PASS: TestLoadConfigErrors/SQS_sem_região (0.00s)
    --- PASS: TestLoadConfigErrors/inteiro_inválido (0.00s)
    --- PASS: TestLoadConfigErrors/duração_inválida (0.00s)
    --- PASS: TestLoadConfigErrors/duração_não_positiva (0.00s)
=== RUN   TestValidIdempotencyKey
--- PASS: TestValidIdempotencyKey (0.00s)
=== RUN   TestHealthEndpoints
--- PASS: TestHealthEndpoints (0.00s)
=== RUN   TestCreateDonation
--- PASS: TestCreateDonation (0.00s)
=== RUN   TestCreateDonationValidation
=== RUN   TestCreateDonationValidation/json_inválido
=== RUN   TestCreateDonationValidation/dois_objetos
=== RUN   TestCreateDonationValidation/tipo_errado
=== RUN   TestCreateDonationValidation/amount_muito_alto
=== RUN   TestCreateDonationValidation/donor_name_vazio
=== RUN   TestCreateDonationValidation/donor_name_extenso
=== RUN   TestCreateDonationValidation/amount_zero
=== RUN   TestCreateDonationValidation/amount_negativo
=== RUN   TestCreateDonationValidation/amount_3_decimais
=== RUN   TestCreateDonationValidation/ngo_id_ausente
--- PASS: TestCreateDonationValidation (0.00s)
    --- PASS: TestCreateDonationValidation/json_inválido (0.00s)
    --- PASS: TestCreateDonationValidation/dois_objetos (0.00s)
    --- PASS: TestCreateDonationValidation/tipo_errado (0.00s)
    --- PASS: TestCreateDonationValidation/amount_muito_alto (0.00s)
    --- PASS: TestCreateDonationValidation/donor_name_vazio (0.00s)
    --- PASS: TestCreateDonationValidation/donor_name_extenso (0.00s)
    --- PASS: TestCreateDonationValidation/amount_zero (0.00s)
    --- PASS: TestCreateDonationValidation/amount_negativo (0.00s)
    --- PASS: TestCreateDonationValidation/amount_3_decimais (0.00s)
    --- PASS: TestCreateDonationValidation/ngo_id_ausente (0.00s)
=== RUN   TestCreateDonationIdempotency
--- PASS: TestCreateDonationIdempotency (0.00s)
=== RUN   TestCreateDonationStoreError
--- PASS: TestCreateDonationStoreError (0.00s)
=== RUN   TestListDonationsPagination
--- PASS: TestListDonationsPagination (0.00s)
=== RUN   TestListDonationsEmptyIsArray
--- PASS: TestListDonationsEmptyIsArray (0.00s)
=== RUN   TestListDonationsStoreError
--- PASS: TestListDonationsStoreError (0.00s)
=== RUN   TestMethodNotAllowedAndNotFound
--- PASS: TestMethodNotAllowedAndNotFound (0.00s)
=== RUN   TestRecovererReturns500
--- PASS: TestRecovererReturns500 (0.00s)
=== RUN   TestOutboxWorkerPublishesAndSchedulesRetry
--- PASS: TestOutboxWorkerPublishesAndSchedulesRetry (0.00s)
=== RUN   TestOutboxWorkerClaimError
--- PASS: TestOutboxWorkerClaimError (0.00s)
=== RUN   TestOutboxBackoffIsCapped
--- PASS: TestOutboxBackoffIsCapped (0.00s)
=== RUN   TestOutboxWorkerRunStopsOnCancel
--- PASS: TestOutboxWorkerRunStopsOnCancel (0.02s)
=== RUN   TestSQSPublisherMessage
--- PASS: TestSQSPublisherMessage (0.00s)
=== RUN   TestIntegrationCreateAndList
--- PASS: TestIntegrationCreateAndList (0.09s)
=== RUN   TestIntegrationConstraintsRejectInvalidData
--- PASS: TestIntegrationConstraintsRejectInvalidData (0.06s)
=== RUN   TestIntegrationIdempotencyUnderConcurrency
--- PASS: TestIntegrationIdempotencyUnderConcurrency (0.07s)
=== RUN   TestIntegrationOutboxClaimAndRetry
--- PASS: TestIntegrationOutboxClaimAndRetry (0.07s)
=== RUN   TestIntegrationWorkerEndToEnd
--- PASS: TestIntegrationWorkerEndToEnd (0.06s)
PASS
coverage: 67.2% of statements
ok  	donation-service	1.381s	coverage: 67.2% of statements
```

</details>

<details><summary>pytest (ngo-service)</summary>

```text
....................                                                     [100%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.13.18-final-0 _______________

Name                                   Stmts   Miss  Cover
----------------------------------------------------------
app.py                                   101      8    92%
config.py                                 32      0   100%
logging_setup.py                          20      0   100%
migrate.py                                70     23    67%
repository.py                             63      3    95%
tests/conftest.py                         37      1    97%
tests/test_app.py                         66      0   100%
tests/test_config.py                      16      0   100%
tests/test_repository_integration.py      30      0   100%
validation.py                             39      2    95%
----------------------------------------------------------
TOTAL                                    474     37    92%
20 passed in 0.16s
```

</details>

<details><summary>pytest (volunteer-service)</summary>

```text
...................                                                      [100%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.13.18-final-0 _______________

Name                  Stmts   Miss  Cover
-----------------------------------------
app.py                   95      6    94%
config.py                22      0   100%
logging_setup.py         20      0   100%
repository.py            89      4    96%
tests/conftest.py        27      0   100%
tests/test_app.py        82      0   100%
tests/test_units.py      26      0   100%
validation.py            48      2    96%
-----------------------------------------
TOTAL                   409     12    97%
19 passed in 1.01s
```

</details>

<details><summary>log donation-service (instância A)</summary>

```text
","payload":"{\"id\": 1, \"amount\": 150.75, \"ngo_id\": 1, \"status\": \"APPROVED\", \"created_at\": \"2026-12-12T12:32:19.354102-03:00\", \"donor_name\": \"Maria Verificação\"}"}
{"time":"2026-12-12T12:32:19.460657861-03:00","level":"INFO","msg":"evento publicado","service":"donation-service","event_id":1,"donation_id":1,"event_type":"DonationCreated"}
{"time":"2026-12-12T12:32:19.471051209-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":409,"duration_ms":0.704}
{"time":"2026-12-12T12:32:19.47164657-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.041}
{"time":"2026-12-12T12:32:19.472276655-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.033}
{"time":"2026-12-12T12:32:19.472675781-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.03}
{"time":"2026-12-12T12:32:19.473059067-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.025}
{"time":"2026-12-12T12:32:19.473420258-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.024}
{"time":"2026-12-12T12:32:19.473773302-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.016}
{"time":"2026-12-12T12:32:19.47664083-03:00","level":"INFO","msg":"doação registrada","service":"donation-service","donation_id":4,"ngo_id":2,"amount":10}
{"time":"2026-12-12T12:32:19.476658876-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":201,"duration_ms":2.556}
{"time":"2026-12-12T12:32:19.479308337-03:00","level":"INFO","msg":"doação registrada","service":"donation-service","donation_id":5,"ngo_id":2,"amount":11}
{"time":"2026-12-12T12:32:19.479324027-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":201,"duration_ms":2.134}
{"time":"2026-12-12T12:32:19.482050292-03:00","level":"INFO","msg":"doação registrada","service":"donation-service","donation_id":6,"ngo_id":2,"amount":12}
{"time":"2026-12-12T12:32:19.482062607-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":201,"duration_ms":2.344}
{"time":"2026-12-12T12:32:19.484129294-03:00","level":"INFO","msg":"doação registrada","service":"donation-service","donation_id":7,"ngo_id":2,"amount":13}
{"time":"2026-12-12T12:32:19.484142591-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":201,"duration_ms":1.756}
{"time":"2026-12-12T12:32:19.485017024-03:00","level":"INFO","msg":"request","service":"donation-service","method":"GET","path":"/donations","status":200,"duration_ms":0.538}
{"time":"2026-12-12T12:32:19.48565705-03:00","level":"INFO","msg":"request","service":"donation-service","method":"GET","path":"/donations","status":200,"duration_ms":0.309}
{"time":"2026-12-12T12:32:19.485978663-03:00","level":"INFO","msg":"request","service":"donation-service","method":"GET","path":"/donations","status":400,"duration_ms":0.013}
{"time":"2026-12-12T12:32:19.658066268-03:00","level":"INFO","msg":"SQS não configurado; evento apenas registrado em log","service":"donation-service","event_id":"3","event_type":"DonationCreated","payload":"{\"id\": 5, \"amount\": 11, \"ngo_id\": 2, \"status\": \"APPROVED\", \"created_at\": \"2026-12-12T12:32:19.477242-03:00\", \"donor_name\": \"Doador 1\"}"}
{"time":"2026-12-12T12:32:19.659875052-03:00","level":"INFO","msg":"evento publicado","service":"donation-service","event_id":3,"donation_id":5,"event_type":"DonationCreated"}
{"time":"2026-12-12T12:32:19.659885375-03:00","level":"INFO","msg":"SQS não configurado; evento apenas registrado em log","service":"donation-service","event_id":"5","event_type":"DonationCreated","payload":"{\"id\": 7, \"amount\": 13, \"ngo_id\": 2, \"status\": \"APPROVED\", \"created_at\": \"2026-12-12T12:32:19.482438-03:00\", \"donor_name\": \"Doador 3\"}"}
{"time":"2026-12-12T12:32:19.661844505-03:00","level":"INFO","msg":"evento publicado","service":"donation-service","event_id":5,"donation_id":7,"event_type":"DonationCreated"}
{"time":"2026-12-12T12:32:19.661854024-03:00","level":"INFO","msg":"SQS não configurado; evento apenas registrado em log","service":"donation-service","event_id":"4","event_type":"DonationCreated","payload":"{\"id\": 6, \"amount\": 12, \"ngo_id\": 2, \"status\": \"APPROVED\", \"created_at\": \"2026-12-12T12:32:19.479782-03:00\", \"donor_name\": \"Doador 2\"}"}
{"time":"2026-12-12T12:32:19.663684912-03:00","level":"INFO","msg":"evento publicado","service":"donation-service","event_id":4,"donation_id":6,"event_type":"DonationCreated"}
{"time":"2026-12-12T12:32:19.66369407-03:00","level":"INFO","msg":"SQS não configurado; evento apenas registrado em log","service":"donation-service","event_id":"2","event_type":"DonationCreated","payload":"{\"id\": 4, \"amount\": 10, \"ngo_id\": 2, \"status\": \"APPROVED\", \"created_at\": \"2026-12-12T12:32:19.474211-03:00\", \"donor_name\": \"Doador 0\"}"}
{"time":"2026-12-12T12:32:19.665059609-03:00","level":"INFO","msg":"evento publicado","service":"donation-service","event_id":2,"donation_id":4,"event_type":"DonationCreated"}
{"time":"2026-12-12T12:32:19.997130856-03:00","level":"INFO","msg":"sinal de término recebido; iniciando graceful shutdown","service":"donation-service"}
{"time":"2026-12-12T12:32:19.997211948-03:00","level":"INFO","msg":"worker do outbox finalizado","service":"donation-service"}
{"time":"2026-12-12T12:32:19.997216492-03:00","level":"INFO","msg":"donation-service finalizado","service":"donation-service"}
```

</details>

<details><summary>log donation-service (instância B, SQS fora)</summary>

```text
{"time":"2026-12-12T12:32:20.00480816-03:00","level":"INFO","msg":"conectado ao PostgreSQL","service":"donation-service","attempt":1}
{"time":"2026-12-12T12:32:20.005046395-03:00","level":"INFO","msg":"integração com AWS SQS ativada","service":"donation-service","queue_url":"http://127.0.0.1:35655/123456789012/solidary-donations"}
{"time":"2026-12-12T12:32:20.005116669-03:00","level":"INFO","msg":"donation-service rodando","service":"donation-service","port":"54147"}
{"time":"2026-12-12T12:32:20.005138942-03:00","level":"INFO","msg":"worker do outbox iniciado","service":"donation-service","interval":"200ms","batch_size":50}
{"time":"2026-12-12T12:32:20.305526327-03:00","level":"INFO","msg":"doação registrada","service":"donation-service","donation_id":8,"ngo_id":3,"amount":99.9}
{"time":"2026-12-12T12:32:20.305625027-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":201,"duration_ms":5.321}
{"time":"2026-12-12T12:32:20.520279803-03:00","level":"WARN","msg":"falha ao publicar evento; nova tentativa agendada","service":"donation-service","event_id":6,"donation_id":8,"attempt":1,"retry_in":"1s","error":"operation error SQS: SendMessage, exceeded maximum number of attempts, 3, https response error StatusCode: 0, RequestID: , request send failed, Post \"http://127.0.0.1:9/\": dial tcp 127.0.0.1:9: connect: connection refused"}
{"time":"2026-12-12T12:32:20.863366047-03:00","level":"INFO","msg":"sinal de término recebido; iniciando graceful shutdown","service":"donation-service"}
{"time":"2026-12-12T12:32:20.863439377-03:00","level":"INFO","msg":"worker do outbox finalizado","service":"donation-service"}
{"time":"2026-12-12T12:32:20.863446688-03:00","level":"INFO","msg":"donation-service finalizado","service":"donation-service"}
```

</details>
