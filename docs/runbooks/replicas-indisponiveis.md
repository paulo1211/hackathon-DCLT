# SolidaryTechReplicasIndisponiveis

Um Deployment está com menos réplicas prontas do que o desejado há 2 minutos. O readiness dos
serviços checa a dependência principal (PostgreSQL ou DynamoDB), então este é o alerta que dispara
quando o banco cai.

## Diagnóstico

```bash
kubectl -n solidarytech get pods -l app.kubernetes.io/name=<serviço>
kubectl -n solidarytech describe pod <pod>          # eventos: imagem, probe, OOM, agendamento
kubectl -n solidarytech logs <pod> | grep readiness  # "readiness: banco indisponível"
```

- Probe de readiness falhando com "banco indisponível": o problema é o banco, não o pod. Confira o
  RDS no console (status, eventos, conexões) e o Security Group.
- Pod em Pending: falta capacidade nos nós; veja o Cluster Autoscaler ou aumente o node group.
- ImagePullBackOff: a tag no overlay não existe no ECR; confira a última execução da pipeline.

## Correção

Os serviços reconectam sozinhos quando o banco volta: não reinicie os pods. Com o banco no ar, as
réplicas voltam a ficar prontas em até 30 segundos e o alerta resolve.
