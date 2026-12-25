# Runbooks

Cada alerta do Prometheus (gitops/observability/config) aponta para um destes arquivos pela
annotation `runbook_url`. A mensagem no canal de alertas traz o link.

| Alerta | Severidade | Runbook |
|---|---|---|
| SolidaryTechAltaTaxaDeErros | critical | [alta-taxa-de-erros.md](alta-taxa-de-erros.md) |
| SolidaryTechLatenciaAlta | warning | [latencia-alta.md](latencia-alta.md) |
| SolidaryTechReplicasIndisponiveis | critical | [replicas-indisponiveis.md](replicas-indisponiveis.md) |
| SolidaryTechPodReiniciando | warning | [pod-reiniciando.md](pod-reiniciando.md) |
| SolidaryTechHPANoMaximo | warning | [hpa-no-maximo.md](hpa-no-maximo.md) |
| SolidaryTechOutboxAcumulando | warning | [outbox-acumulando.md](outbox-acumulando.md) |
| SolidaryTechPublicacaoSQSFalhando | critical | [outbox-acumulando.md](outbox-acumulando.md) |
| SolidaryTechDLQComMensagens | warning | [dlq-com-mensagens.md](dlq-com-mensagens.md) |
| SolidaryTechRDSConexoesAltas | warning | [rds-conexoes-altas.md](rds-conexoes-altas.md) |

Comandos comuns, com o kubeconfig do ambiente (`make kubeconfig`):

```bash
kubectl -n solidarytech get pods,hpa
kubectl -n solidarytech logs deploy/<serviço> --since=15m | jq 'select(.level != "INFO")'
kubectl -n observability port-forward svc/grafana 3000:80   # dashboard SolidaryTech: Visão Geral
```
