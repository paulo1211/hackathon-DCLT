# Verificação - Fase 1: Cultura DevOps, Cloud e Arquitetura

- **Executado em:** 12/12/2026 19:56:42 (26s)
- **Commit:** `97b3c49 + alterações não commitadas`
- **Resultado:** 85/85 aprovados, 0 falhas, 0 avisos

| Resultado | Área | Verificação | Detalhe |
|---|---|---|---|
| ok | Ambiente | [Pré-requisitos] Docker ou Podman disponível | podman |
| ok | Ambiente | [Pré-requisitos] Ambientes Python (uv) prontos |  |
| ok | Repositório | [Estrutura e documentação] Arquivos de higiene do repositório presentes | 6/6 |
| ok | Repositório | [Estrutura e documentação] Nenhum .env versionado no Git | ok |
| ok | Repositório | [Estrutura e documentação] .env é ignorado pelo .gitignore |  |
| ok | Documentação | [Estrutura e documentação] Documento de arquitetura com diagramas (C4 + sequência) | 3 diagramas |
| ok | Documentação | [Estrutura e documentação] ADRs registradas (mínimo 7) | 12 ADRs |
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
| ok | Qualidade | [Qualidade de código] Python: ruff format | 25 files already formatted |
| ok | Dependências | [Vulnerabilidades conhecidas (SCA)] donation-service: govulncheck sem vulnerabilidades alcançáveis | 0 vulnerabilidades |
| ok | Dependências | [Vulnerabilidades conhecidas (SCA)] ngo-service: pip-audit sem vulnerabilidades | 0 vulnerabilidades |
| ok | Dependências | [Vulnerabilidades conhecidas (SCA)] volunteer-service: pip-audit sem vulnerabilidades | 0 vulnerabilidades |
| ok | Ambiente | [Infra de teste] PostgreSQL 16 descartável (podman) | porta 47753 |
| ok | Ambiente | [Infra de teste] Emulador AWS (moto: SQS + DynamoDB com GSI) | http://127.0.0.1:36269 |
| ok | donation | [Infra de teste] donation-service compila |  |
| ok | Testes | [Testes automatizados (unitários + integração)] donation-service: testes passam (com -race) | 23 testes |
| ok | Testes | [Testes automatizados (unitários + integração)] donation-service: testes de integração com PostgreSQL executados (não pulados) | 0 pulados |
| ok | Testes | [Testes automatizados (unitários + integração)] donation-service: cobertura >= 60% | 66.0% |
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
| ok | ngo | [ngo-service ponta a ponta] Datas em ISO 8601 | 2026-12-12T22:57:05.171201+00:00 |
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
| ok | Logs | [volunteer-service ponta a ponta (DynamoDB emulado)] Logs estruturados: 100% das linhas em JSON (app + gunicorn) | 35 linhas JSON |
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
Installed 28 packages in 78ms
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
=== RUN   TestCreateDonationValidation/amount_muito_alto
=== RUN   TestCreateDonationValidation/donor_name_extenso
=== RUN   TestCreateDonationValidation/json_inválido
=== RUN   TestCreateDonationValidation/amount_negativo
=== RUN   TestCreateDonationValidation/ngo_id_ausente
=== RUN   TestCreateDonationValidation/donor_name_vazio
=== RUN   TestCreateDonationValidation/dois_objetos
=== RUN   TestCreateDonationValidation/tipo_errado
=== RUN   TestCreateDonationValidation/amount_zero
=== RUN   TestCreateDonationValidation/amount_3_decimais
--- PASS: TestCreateDonationValidation (0.00s)
    --- PASS: TestCreateDonationValidation/amount_muito_alto (0.00s)
    --- PASS: TestCreateDonationValidation/donor_name_extenso (0.00s)
    --- PASS: TestCreateDonationValidation/json_inválido (0.00s)
    --- PASS: TestCreateDonationValidation/amount_negativo (0.00s)
    --- PASS: TestCreateDonationValidation/ngo_id_ausente (0.00s)
    --- PASS: TestCreateDonationValidation/donor_name_vazio (0.00s)
    --- PASS: TestCreateDonationValidation/dois_objetos (0.00s)
    --- PASS: TestCreateDonationValidation/tipo_errado (0.00s)
    --- PASS: TestCreateDonationValidation/amount_zero (0.00s)
    --- PASS: TestCreateDonationValidation/amount_3_decimais (0.00s)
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
--- PASS: TestOutboxWorkerRunStopsOnCancel (0.01s)
=== RUN   TestSQSPublisherMessage
--- PASS: TestSQSPublisherMessage (0.00s)
=== RUN   TestIntegrationCreateAndList
--- PASS: TestIntegrationCreateAndList (0.10s)
=== RUN   TestIntegrationConstraintsRejectInvalidData
--- PASS: TestIntegrationConstraintsRejectInvalidData (0.09s)
=== RUN   TestIntegrationIdempotencyUnderConcurrency
--- PASS: TestIntegrationIdempotencyUnderConcurrency (0.13s)
=== RUN   TestIntegrationOutboxClaimAndRetry
--- PASS: TestIntegrationOutboxClaimAndRetry (0.11s)
=== RUN   TestIntegrationWorkerEndToEnd
--- PASS: TestIntegrationWorkerEndToEnd (0.12s)
PASS
coverage: 66.0% of statements
ok  	donation-service	1.596s	coverage: 66.0% of statements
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
repository.py                             65      3    95%
tests/conftest.py                         37      1    97%
tests/test_app.py                         66      0   100%
tests/test_config.py                      16      0   100%
tests/test_repository_integration.py      30      0   100%
validation.py                             39      2    95%
----------------------------------------------------------
TOTAL                                    476     37    92%
20 passed in 0.17s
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
19 passed in 1.03s
```

</details>

<details><summary>log donation-service (instância A)</summary>

```text
19:57:02.230788537-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.094}
{"time":"2026-12-12T19:57:02.231749673-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.064}
{"time":"2026-12-12T19:57:02.232457125-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.055}
{"time":"2026-12-12T19:57:02.233050108-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.022}
{"time":"2026-12-12T19:57:02.233461294-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.031}
{"time":"2026-12-12T19:57:02.233770678-03:00","level":"INFO","msg":"SQS não configurado; evento apenas registrado em log","service":"donation-service","event_id":"1","event_type":"DonationCreated","payload":"{\"id\": 1, \"amount\": 150.75, \"ngo_id\": 1, \"status\": \"APPROVED\", \"created_at\": \"2026-12-12T19:57:02.128645-03:00\", \"donor_name\": \"Maria Verificação\"}"}
{"time":"2026-12-12T19:57:02.234017669-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":400,"duration_ms":0.018}
{"time":"2026-12-12T19:57:02.236276697-03:00","level":"INFO","msg":"evento publicado","service":"donation-service","event_id":1,"donation_id":1,"event_type":"DonationCreated"}
{"time":"2026-12-12T19:57:02.243669012-03:00","level":"INFO","msg":"doação registrada","service":"donation-service","donation_id":4,"ngo_id":2,"amount":10}
{"time":"2026-12-12T19:57:02.24369518-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":201,"duration_ms":9.307}
{"time":"2026-12-12T19:57:02.246236778-03:00","level":"INFO","msg":"doação registrada","service":"donation-service","donation_id":5,"ngo_id":2,"amount":11}
{"time":"2026-12-12T19:57:02.246253485-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":201,"duration_ms":2.048}
{"time":"2026-12-12T19:57:02.248931376-03:00","level":"INFO","msg":"doação registrada","service":"donation-service","donation_id":6,"ngo_id":2,"amount":12}
{"time":"2026-12-12T19:57:02.248964174-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":201,"duration_ms":2.298}
{"time":"2026-12-12T19:57:02.253240022-03:00","level":"INFO","msg":"doação registrada","service":"donation-service","donation_id":7,"ngo_id":2,"amount":13}
{"time":"2026-12-12T19:57:02.253267711-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":201,"duration_ms":3.624}
{"time":"2026-12-12T19:57:02.255050838-03:00","level":"INFO","msg":"request","service":"donation-service","method":"GET","path":"/donations","status":200,"duration_ms":1.148}
{"time":"2026-12-12T19:57:02.256156774-03:00","level":"INFO","msg":"request","service":"donation-service","method":"GET","path":"/donations","status":200,"duration_ms":0.565}
{"time":"2026-12-12T19:57:02.256687286-03:00","level":"INFO","msg":"request","service":"donation-service","method":"GET","path":"/donations","status":400,"duration_ms":0.024}
{"time":"2026-12-12T19:57:02.436431279-03:00","level":"INFO","msg":"SQS não configurado; evento apenas registrado em log","service":"donation-service","event_id":"3","event_type":"DonationCreated","payload":"{\"id\": 5, \"amount\": 11, \"ngo_id\": 2, \"status\": \"APPROVED\", \"created_at\": \"2026-12-12T19:57:02.244321-03:00\", \"donor_name\": \"Doador 1\"}"}
{"time":"2026-12-12T19:57:02.439081326-03:00","level":"INFO","msg":"evento publicado","service":"donation-service","event_id":3,"donation_id":5,"event_type":"DonationCreated"}
{"time":"2026-12-12T19:57:02.439108005-03:00","level":"INFO","msg":"SQS não configurado; evento apenas registrado em log","service":"donation-service","event_id":"5","event_type":"DonationCreated","payload":"{\"id\": 7, \"amount\": 13, \"ngo_id\": 2, \"status\": \"APPROVED\", \"created_at\": \"2026-12-12T19:57:02.249755-03:00\", \"donor_name\": \"Doador 3\"}"}
{"time":"2026-12-12T19:57:02.44122921-03:00","level":"INFO","msg":"evento publicado","service":"donation-service","event_id":5,"donation_id":7,"event_type":"DonationCreated"}
{"time":"2026-12-12T19:57:02.441263736-03:00","level":"INFO","msg":"SQS não configurado; evento apenas registrado em log","service":"donation-service","event_id":"4","event_type":"DonationCreated","payload":"{\"id\": 6, \"amount\": 12, \"ngo_id\": 2, \"status\": \"APPROVED\", \"created_at\": \"2026-12-12T19:57:02.246728-03:00\", \"donor_name\": \"Doador 2\"}"}
{"time":"2026-12-12T19:57:02.443728916-03:00","level":"INFO","msg":"evento publicado","service":"donation-service","event_id":4,"donation_id":6,"event_type":"DonationCreated"}
{"time":"2026-12-12T19:57:02.443762139-03:00","level":"INFO","msg":"SQS não configurado; evento apenas registrado em log","service":"donation-service","event_id":"2","event_type":"DonationCreated","payload":"{\"id\": 4, \"amount\": 10, \"ngo_id\": 2, \"status\": \"APPROVED\", \"created_at\": \"2026-12-12T19:57:02.238522-03:00\", \"donor_name\": \"Doador 0\"}"}
{"time":"2026-12-12T19:57:02.44598582-03:00","level":"INFO","msg":"evento publicado","service":"donation-service","event_id":2,"donation_id":4,"event_type":"DonationCreated"}
{"time":"2026-12-12T19:57:02.87453269-03:00","level":"INFO","msg":"sinal de término recebido; iniciando graceful shutdown","service":"donation-service"}
{"time":"2026-12-12T19:57:02.874629762-03:00","level":"INFO","msg":"worker do outbox finalizado","service":"donation-service"}
{"time":"2026-12-12T19:57:02.874637213-03:00","level":"INFO","msg":"donation-service finalizado","service":"donation-service"}
```

</details>

<details><summary>log donation-service (instância B, SQS fora)</summary>

```text
{"time":"2026-12-12T19:57:02.891385776-03:00","level":"INFO","msg":"conectado ao PostgreSQL","service":"donation-service","attempt":1}
{"time":"2026-12-12T19:57:02.891826572-03:00","level":"INFO","msg":"integração com AWS SQS ativada","service":"donation-service","queue_url":"http://127.0.0.1:36269/123456789012/solidary-donations"}
{"time":"2026-12-12T19:57:02.891945011-03:00","level":"INFO","msg":"donation-service rodando","service":"donation-service","port":"38005"}
{"time":"2026-12-12T19:57:02.891991299-03:00","level":"INFO","msg":"worker do outbox iniciado","service":"donation-service","interval":"200ms","batch_size":50}
{"time":"2026-12-12T19:57:03.189684918-03:00","level":"INFO","msg":"doação registrada","service":"donation-service","donation_id":8,"ngo_id":3,"amount":99.9}
{"time":"2026-12-12T19:57:03.189737318-03:00","level":"INFO","msg":"request","service":"donation-service","method":"POST","path":"/donations","status":201,"duration_ms":7.214}
{"time":"2026-12-12T19:57:03.375412055-03:00","level":"WARN","msg":"falha ao publicar evento; nova tentativa agendada","service":"donation-service","event_id":6,"donation_id":8,"attempt":1,"retry_in":"1s","error":"operation error SQS: SendMessage, exceeded maximum number of attempts, 3, https response error StatusCode: 0, RequestID: , request send failed, Post \"http://127.0.0.1:9/\": dial tcp 127.0.0.1:9: connect: connection refused"}
{"time":"2026-12-12T19:57:03.748339396-03:00","level":"INFO","msg":"sinal de término recebido; iniciando graceful shutdown","service":"donation-service"}
{"time":"2026-12-12T19:57:03.748396859-03:00","level":"INFO","msg":"worker do outbox finalizado","service":"donation-service"}
{"time":"2026-12-12T19:57:03.748403203-03:00","level":"INFO","msg":"donation-service finalizado","service":"donation-service"}
```

</details>
