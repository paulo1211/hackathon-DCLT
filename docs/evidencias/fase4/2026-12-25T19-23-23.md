# Verificação - Fase 4: observabilidade, APM e resposta a incidentes

- **Executado em:** 25/12/2026 19:23:23 (203s)
- **Commit:** `0e7ae6c + alterações não commitadas`
- **Resultado:** 53/53 aprovados, 0 falhas, 0 avisos

| Resultado | Área | Verificação | Detalhe |
|---|---|---|---|
| ok | Traces | [Instrumentação] donation-service usa sdk |  |
| ok | Traces | [Instrumentação] donation-service usa otelhttp |  |
| ok | Traces | [Instrumentação] donation-service usa otelsql |  |
| ok | Traces | [Instrumentação] donation-service usa otelslog |  |
| ok | Traces | [Instrumentação] ngo-service: SDK, Flask e psycopg2 instrumentados |  |
| ok | Traces | [Instrumentação] volunteer-service: SDK, Flask e botocore instrumentados |  |
| ok | Traces | [Instrumentação] outbox guarda o contexto do trace para o worker continuar |  |
| ok | Traces | [Instrumentação] traceparent vai nos atributos da mensagem do SQS |  |
| ok | Logs | [Instrumentação] ngo-service: logs com trace_id |  |
| ok | Logs | [Instrumentação] volunteer-service: logs com trace_id |  |
| ok | Logs | [Instrumentação] donation-service: logs com trace_id |  |
| ok | ArgoCD | [Stack no GitOps] Application kube-prometheus-stack |  |
| ok | ArgoCD | [Stack no GitOps] Application loki |  |
| ok | ArgoCD | [Stack no GitOps] Application tempo |  |
| ok | ArgoCD | [Stack no GitOps] Application otel-collector |  |
| ok | ArgoCD | [Stack no GitOps] Application cloudwatch-exporter |  |
| ok | ArgoCD | [Stack no GitOps] Application observability-config |  |
| ok | ArgoCD | [Stack no GitOps] charts com versão fixa |  |
| ok | ArgoCD | [Stack no GitOps] app-of-apps inclui a observabilidade |  |
| ok | ArgoCD | [Stack no GitOps] projeto observability separado do projeto dos serviços |  |
| ok | New Relic | [Stack no GitOps] coletor de produção exporta para o New Relic por OTLP |  |
| ok | New Relic | [Stack no GitOps] license key vem de Secret, não do Git |  |
| ok | Kustomize | [Dashboards e alertas] overlays local e production renderizam | 7 e 6 objetos |
| ok | Dashboard | [Dashboards e alertas] dashboard versionado e carregado pelo sidecar do Grafana |  |
| ok | Dashboard | [Dashboards e alertas] painel com http_server_request_duration_seconds |  |
| ok | Dashboard | [Dashboards e alertas] painel com donations_created_total |  |
| ok | Dashboard | [Dashboards e alertas] painel com outbox_pending |  |
| ok | Dashboard | [Dashboards e alertas] painel com kube_deployment_status_replicas_available |  |
| ok | Dashboard | [Dashboards e alertas] painel com aws_sqs_ |  |
| ok | Alertas | [Dashboards e alertas] regras de alerta definidas | 9 regras |
| ok | Alertas | [Dashboards e alertas] todo alerta aponta para um runbook que existe |  |
| ok | Alertas | [Dashboards e alertas] ao menos um alerta dispara o self-healing |  |
| ok | Alertas | [Dashboards e alertas] Alertmanager entrega no canal (Discord) com URL vinda de Secret |  |
| ok | Alertas | [Dashboards e alertas] restart suprimido quando as réplicas já estão indisponíveis |  |
| ok | RBAC | [Self-healing] Role do self-healing no namespace dos serviços |  |
| ok | RBAC | [Self-healing] permissão mínima: get e patch só nos três Deployments | get, patch |
| ok | Testes | [Self-healing] testes do self-healing | 2 passed in 0.02s |
| ok | Stack | [Ponta a ponta no kind] pods da observabilidade prontos | n met
pod/loki-0 condition met
pod/otel-collector-786bb84c95-7x6gl condition met
pod/prometheus-kps-prometheus-0 condition met
pod/self-healing-848b947fff-prn8z condition met
pod/tempo-0 condition met |
| ok | Fluxo | [Ponta a ponta no kind] ONG cadastrada no cluster | HTTP 201 |
| ok | Fluxo | [Ponta a ponta no kind] doação criada no cluster | HTTP 201 |
| ok | Traces | [Ponta a ponta no kind] doação vira um único trace: HTTP, PostgreSQL e publicação no SQS | POST /donations, SQS.SendMessage, send DonationCreated, sql.conn.begin_tx, sql.conn.exec, sql.conn.query, sql.tx.commit |
| ok | Logs | [Ponta a ponta no kind] log da doação no Loki com o mesmo trace_id | evento publicado |
| ok | Métricas | [Ponta a ponta no kind] http_server_request_duration_seconds_count no Prometheus |  |
| ok | Métricas | [Ponta a ponta no kind] donations_created_total no Prometheus |  |
| ok | Métricas | [Ponta a ponta no kind] outbox_pending no Prometheus |  |
| ok | Métricas | [Ponta a ponta no kind] ngos_created_total no Prometheus |  |
| ok | Alertas | [Ponta a ponta no kind] regras da SolidaryTech carregadas no Prometheus | solidarytech.eventos, solidarytech.servicos |
| ok | Incidente | [Ponta a ponta no kind] banco fora dispara alerta no Alertmanager em menos de 5 minutos | 171s |
| ok | Incidente | [Ponta a ponta no kind] alerta traz o link do runbook |  |
| ok | Incidente | [Ponta a ponta no kind] serviços voltam sozinhos quando o banco volta |  |
| ok | Self-healing | [Ponta a ponta no kind] recusa chamada sem token | HTTP 401 |
| ok | Self-healing | [Ponta a ponta no kind] alerta com remediation=restart reinicia o Deployment | HTTP 200 |
| ok | Self-healing | [Ponta a ponta no kind] rollout restart aplicado no volunteer-service |  |

## Saídas das ferramentas

<details><summary>Pods da observabilidade</summary>

```text
NAME                                                      READY   STATUS    RESTARTS   AGE
alertmanager-kps-alertmanager-0                           2/2     Running   0          8m42s
grafana-56cbfd66f-swhzp                                   3/3     Running   0          8m56s
kps-operator-8648fc5875-c7ddx                             1/1     Running   0          8m56s
kube-prometheus-stack-kube-state-metrics-8fb7f7f4-rwdnl   1/1     Running   0          8m56s
loki-0                                                    2/2     Running   0          7m52s
otel-collector-786bb84c95-7x6gl                           1/1     Running   0          6m11s
prometheus-kps-prometheus-0                               2/2     Running   0          8m42s
self-healing-848b947fff-prn8z                             1/1     Running   0          81s
tempo-0                                                   1/1     Running   0          7m4s
```

</details>

<details><summary>Spans do trace da doação</summary>

```text
POST /donations
SQS.SendMessage
send DonationCreated
sql.conn.begin_tx
sql.conn.exec
sql.conn.query
sql.tx.commit
```

</details>

<details><summary>Alerta disparado com o banco fora</summary>

```text
{
  "alertname": "SolidaryTechReplicasIndisponiveis",
  "container": "kube-state-metrics",
  "deployment": "donation-service",
  "endpoint": "http",
  "instance": "10.244.2.10:8080",
  "job": "kube-state-metrics",
  "namespace": "solidarytech",
  "pod": "kube-prometheus-stack-kube-state-metrics-8fb7f7f4-rwdnl",
  "prometheus": "observability/kps-prometheus",
  "service": "donation-service",
  "severity": "critical"
}
```

</details>

<details><summary>Log do self-healing</summary>

```text
{"time": "2026-12-25 22:22:10,123", "level": "INFO", "service": "self-healing", "message": "iniciado", "namespace": "solidarytech", "allowlist": ["donation-service", "ngo-service", "volunteer-service"], "cooldown": 900}
{"time": "2026-12-25 22:22:10,996", "level": "INFO", "service": "self-healing", "message": "requisição recusada: token ausente ou inválido"}
{"time": "2026-12-25 22:22:11,001", "level": "INFO", "service": "self-healing", "message": "rollout restart", "deployment": "volunteer-service", "namespace": "solidarytech", "alert": "SolidaryTechAltaTaxaDeErros"}
{"time": "2026-12-25 22:22:21,035", "level": "INFO", "service": "self-healing", "message": "rollout concluído", "deployment": "volunteer-service", "seconds": 10}
```

</details>
