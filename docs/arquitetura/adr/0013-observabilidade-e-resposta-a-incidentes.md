# ADR 0013 - Observabilidade e resposta automática a incidentes

Status: aceita
Data: 15/12/2026

## Contexto

A Fase 4 pede logs, métricas e traces correlacionados, um APM com distributed tracing, dashboards,
alertas com runbook e alguma automação de resposta. A doação passa por três etapas assíncronas
(requisição HTTP, transação no PostgreSQL e publicação no SQS pelo worker do outbox), e o trace
precisa mostrar as três juntas.

## Decisão

- Os três serviços usam os SDKs do OpenTelemetry e exportam traces, métricas e logs por OTLP/HTTP.
  Sem `OTEL_EXPORTER_OTLP_ENDPOINT`, ou com `OTEL_SDK_DISABLED=true`, a telemetria fica desligada,
  então testes e o ambiente local sem coletor não mudam.
- O donation-service guarda o `traceparent` da requisição na linha do outbox (coluna
  `trace_context`). O worker abre um span PRODUCER filho desse contexto, e o `traceparent` também vai
  nos atributos da mensagem do SQS. A publicação, que acontece segundos depois, aparece no mesmo trace
  da doação, e um consumidor futuro pode continuar o trace.
- Os logs continuam em JSON no stdout, agora com `trace_id` e `span_id`, e também saem por OTLP.
- Um coletor OpenTelemetry (gateway) no namespace `observability` entrega traces ao Tempo, métricas
  ao Prometheus e logs ao Loki. Em produção ele também envia os três sinais ao New Relic (ADR 0007).
  O Grafana liga log e trace nos dois sentidos pelo `trace_id`.
- Métricas de negócio: doações criadas e valor doado, eventos pendentes, publicados e com falha no
  outbox, ONGs e voluntários cadastrados. As métricas de SQS, RDS e DynamoDB vêm do CloudWatch por um
  exportador com role própria (Pod Identity), só na AWS.
- Alertas em `PrometheusRule`, cada um com `runbook_url` para `docs/runbooks`. O Alertmanager envia ao
  Discord. Os alertas com `remediation=restart` também chamam o self-healing, que faz `rollout restart`
  do Deployment com RBAC limitado aos três serviços, token obrigatório e cooldown de 15 minutos. Uma
  regra de inibição impede o restart quando as réplicas já estão indisponíveis (banco fora), caso em
  que reiniciar não resolve.
- Toda a stack é instalada pelo ArgoCD a partir de charts com versão fixa, num projeto próprio
  (`observability`). Segredos (senha do Grafana, token do self-healing, webhook do canal e license key
  do New Relic) são criados pelo Terraform e não passam pelo Git.

## Consequências

Uma doação vira um único trace HTTP, PostgreSQL e SQS, tanto no Tempo quanto no New Relic. Trocar o
APM exige mudar só o coletor.

A stack ocupa cerca de 2 GB de memória no cluster, por isso os nós passaram de `t3.medium` para
`t3.large`. Prometheus, Loki e Tempo usam disco efêmero: a retenção de 3 dias só vale enquanto os pods
não forem recriados, o que basta para o ambiente de estudo. Em produção de verdade seriam volumes EBS
ou o armazenamento em S3 do Loki e do Tempo.
