# ADR 0007 - New Relic como APM

Status: aceita
Data: 12/12/2026

## Contexto

O Hackathon exige uma ferramenta de APM (Datadog ou New Relic) com distributed tracing e com os recursos
de IA da ferramenta ativos para detectar anomalias.

## Decisão

Usar o New Relic, recebendo a telemetria via OpenTelemetry (OTLP) a partir do OpenTelemetry Collector.
Os motivos foram:

- o plano gratuito cobre 100 GB por mês de ingestão, o que não gera custo para a ONG;
- o Applied Intelligence atende o requisito de detecção de anomalias;
- alertas, SLOs e workflows podem ser declarados no Terraform com o provider `newrelic`;
- o grupo já usou a ferramenta na Fase 4.

Os serviços são instrumentados com os SDKs do OpenTelemetry, e não com o agente do New Relic.

## Consequências

Trocar de ferramenta de APM, por exemplo para o Datadog, exige mudar apenas o Collector, sem mexer no
código dos serviços. Os mesmos dados também alimentam o Prometheus, o Grafana e o Loki.

Perdemos alguns recursos que só o agente nativo oferece, como o profiling.
