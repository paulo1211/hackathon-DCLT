# SolidaryTechPodReiniciando

Um contêiner reiniciou mais de 2 vezes em 10 minutos.

## Diagnóstico

```bash
kubectl -n solidarytech get pods
kubectl -n solidarytech describe pod <pod> | grep -A5 "Last State"   # OOMKilled? Error?
kubectl -n solidarytech logs <pod> --previous
```

- OOMKilled: o limite de memória está baixo para a carga; ajuste `resources.limits.memory`.
- Erro na inicialização (configuração, Secret ausente): a última linha do log `--previous` mostra o motivo.
- Liveness falhando: o processo travou; o trace das últimas requisições ajuda a achar onde.

## Correção

Corrija pelo Git (overlay do serviço) para o ArgoCD aplicar. Se começou depois de um deploy,
reverta a tag.
