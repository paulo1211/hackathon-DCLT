# Observabilidade

Os três serviços exportam traces, métricas e logs com OpenTelemetry. As decisões estão na
[ADR 0013](arquitetura/adr/0013-observabilidade-e-resposta-a-incidentes.md) e na
[ADR 0007](arquitetura/adr/0007-new-relic-como-apm.md).

```mermaid
flowchart LR
  subgraph solidarytech
    ngo[ngo-service] & don[donation-service] & vol[volunteer-service]
  end
  ngo & don & vol -- OTLP/HTTP --> col[Coletor OpenTelemetry]
  col -- traces --> tempo[Tempo]
  col -- métricas --> prom[Prometheus]
  col -- logs --> loki[Loki]
  col -. produção .-> nr[New Relic]
  cw[Exportador CloudWatch] --> prom
  prom --> am[Alertmanager] --> discord[Discord]
  am -- remediation=restart --> sh[Self-healing] -- rollout restart --> solidarytech
  tempo & prom & loki --> grafana[Grafana]
```

## O que é coletado

| Sinal | Origem | Exemplos |
|---|---|---|
| Traces | HTTP (servidor), PostgreSQL, SQS, DynamoDB | `POST /donations` com o INSERT, o commit e o `send DonationCreated` no mesmo trace |
| Métricas HTTP | `http.server.request.duration` (as três linguagens usam a convenção estável) | taxa, erros e p95 por serviço e rota |
| Métricas de negócio | contadores e gauges nos serviços | `donations_created_total`, `donations_amount_total`, `outbox_pending`, `outbox_publish_failures_total`, `ngos_created_total`, `volunteers_registered_total` |
| Métricas do cluster | kube-state-metrics, cAdvisor | réplicas, HPA, CPU, memória, reinícios |
| Métricas AWS | CloudWatch (só na AWS) | mensagens na fila e na DLQ, conexões e CPU do RDS, throttling do DynamoDB |
| Logs | stdout em JSON e OTLP | cada linha com `trace_id` e `span_id` |

## Ambiente local com compose

```bash
make compose-obs-up      # serviços + grafana/otel-lgtm (coletor, Prometheus, Tempo, Loki e Grafana)
make smoke
```

Grafana em http://localhost:3000, sem login. Em Explore:

- Tempo: `{resource.service.name="donation-service" && name="POST /donations"}` mostra o trace da doação
  com os spans do banco e do SQS;
- Loki: `{service_name="donation-service"}`; o campo `trace_id` de cada log abre o trace;
- Prometheus: `sum by (job) (rate(http_server_request_duration_seconds_count[5m]))`.

## Cluster local com kind

```bash
make kind-up        # cluster e serviços
make kind-obs       # Prometheus, Alertmanager, Grafana, Loki, Tempo, coletor e self-healing
make kind-grafana   # http://localhost:3000, usuário admin, senha admin
```

O `kind-obs` usa os mesmos charts, versões e values do ArgoCD, sem o New Relic e o CloudWatch. O
dashboard fica em Dashboards, pasta SolidaryTech, "SolidaryTech: Visão Geral".

## AWS

O ArgoCD instala a stack a partir de `gitops/argocd/primary/observability.yaml`. Os segredos vêm do
Terraform; o webhook do Discord e a license key do New Relic entram por variável de ambiente, nunca
pelo tfvars versionado:

```bash
export TF_VAR_alert_webhook_url='https://discord.com/api/webhooks/...'
export TF_VAR_newrelic_license_key='...'
make tf-apply
terraform -chdir=terraform/envs/primary output -raw grafana_admin_password
kubectl -n observability port-forward svc/grafana 3000:80
```

## Alertas

As regras estão em `gitops/observability/config`. Cada uma tem `runbook_url` para
[docs/runbooks](runbooks/README.md), e a mensagem no Discord traz o link.

| Alerta | Quando | Ação |
|---|---|---|
| SolidaryTechAltaTaxaDeErros | mais de 5% de 5xx por 2 min | Discord e restart pelo self-healing |
| SolidaryTechLatenciaAlta | p95 acima de 500 ms por 5 min | Discord |
| SolidaryTechReplicasIndisponiveis | réplicas prontas abaixo do desejado por 2 min (banco fora, por exemplo) | Discord |
| SolidaryTechPodReiniciando | mais de 2 reinícios em 10 min | Discord |
| SolidaryTechHPANoMaximo | HPA no máximo por 10 min | Discord |
| SolidaryTechOutboxAcumulando | mais de 100 eventos pendentes por 5 min | Discord |
| SolidaryTechPublicacaoSQSFalhando | nenhuma publicação com sucesso em 5 min | Discord |
| SolidaryTechDLQComMensagens | mensagem na DLQ por 5 min | Discord |
| SolidaryTechRDSConexoesAltas | mais de 70 conexões no RDS por 10 min | Discord |

Quando as réplicas estão indisponíveis, o alerta de erros do mesmo serviço é suprimido: com o banco
fora, reiniciar os pods não resolve.

## Self-healing

`gitops/observability/config/base/self-healing`: um serviço pequeno que recebe o webhook do
Alertmanager e faz `rollout restart` do Deployment do alerta. Só aceita requisições com o token do
Secret `self-healing-token`, só age nos três Deployments da SolidaryTech (o RBAC tem a mesma lista),
espera 15 minutos antes de reiniciar o mesmo serviço de novo e registra cada ação no log e no Discord.

O rollback de uma versão com defeito é feito pelo Git: reverter o commit da tag no overlay de produção
faz o ArgoCD aplicar a versão anterior.
