# SolidaryTechAltaTaxaDeErros

Mais de 5% das respostas de um serviço foram 5xx nos últimos 5 minutos.

## Ação automática

O alerta tem `remediation=restart`: o Alertmanager chama o self-healing, que faz `rollout restart`
do Deployment e avisa no canal quando os pods novos ficam prontos. Há cooldown de 15 minutos por
serviço. Se as réplicas estiverem indisponíveis ao mesmo tempo (banco fora, por exemplo), o alerta
é suprimido e o restart não acontece, porque não resolveria.

## Diagnóstico

1. No dashboard, painel "Erros 5xx (%)": qual rota concentra os erros.
2. No Grafana Explore (Loki), filtre os erros do serviço e abra o trace pelo `trace_id`:
   `{service_name="donation-service"} | detected_level="error"`
3. No trace, veja qual span falhou: banco (`sql.*`, `INSERT`), SQS ou DynamoDB.
4. Se começou logo depois de um deploy, compare com a revisão anterior no ArgoCD.

## Correção

- Erro introduzido por deploy: reverta o commit da tag em `gitops/apps/<serviço>/overlays/production`
  (o ArgoCD aplica a versão anterior) ou use `argocd app rollback <serviço>`. O self-heal do ArgoCD
  desfaz mudanças manuais, então a reversão precisa ir pelo Git.
- Dependência fora: siga o runbook de réplicas indisponíveis.
- Se o restart automático não resolveu em 15 minutos, escale para quem está de plantão.
