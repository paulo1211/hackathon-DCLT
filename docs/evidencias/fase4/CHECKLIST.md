# Fase 4 - conferência manual

O `make verify-fase4` cobre a instrumentação, os manifestos e, com o cluster kind no ar (`make kind-up`
e `make kind-obs`), o trace da doação, os logs com `trace_id`, as métricas, o alerta com o banco fora e
o self-healing. Os itens abaixo precisam de alguém olhando ou de captura de tela.

## Antes de tudo

- [ ] `make verify-fase4` sem falhas, com o kind e a observabilidade no ar
- [ ] Conta no New Relic criada e license key em `TF_VAR_newrelic_license_key`
- [ ] Webhook do Discord em `TF_VAR_alert_webhook_url`

## Revisão

- [ ] O grupo concorda com a ADR 0013 (observabilidade e resposta a incidentes)
- [ ] Limiares dos alertas fazem sentido (5% de erros, p95 de 500 ms, 70 conexões no RDS)

## Capturas para o relatório e o vídeo

- [ ] Grafana: dashboard "SolidaryTech: Visão Geral" com tráfego gerado pelo `make smoke`
- [ ] Grafana Explore: trace de `POST /donations` com os spans do PostgreSQL e o `send DonationCreated`
- [ ] Grafana Explore: log no Loki abrindo o trace pelo `trace_id`
- [ ] Mapa de serviços (service graph do Tempo)
- [ ] Prometheus ou Alertmanager com `SolidaryTechReplicasIndisponiveis` disparado com o banco fora
- [ ] Mensagem do alerta no Discord, com o link do runbook
- [ ] Log do self-healing com o rollout restart e a mensagem no Discord
- [ ] New Relic: APM dos três serviços, distributed tracing da doação e service map
- [ ] New Relic: alertas e detecção de anomalias (Applied Intelligence)
