# SolidaryTechOutboxAcumulando e SolidaryTechPublicacaoSQSFalhando

As doações continuam sendo gravadas, mas os eventos DonationCreated não chegam ao SQS. Nenhuma
doação se perde: o evento fica no outbox e o worker tenta de novo com backoff exponencial (até 5 minutos).

## Diagnóstico

```bash
kubectl -n solidarytech logs deploy/donation-service | jq 'select(.message | test("publicar"))'
```

- `AccessDenied`: a role da Pod Identity (ou a LabRole, no Academy) perdeu `sqs:SendMessage`.
- `NonExistentQueue`: a URL da fila no ConfigMap `aws-resources` não bate com a fila criada pelo Terraform.
- Timeout: problema de rede para o endpoint do SQS (NAT Gateway, NetworkPolicy com a porta 443).

No Tempo, os spans `send DonationCreated` com erro mostram a mensagem exata da AWS.

## Correção

Corrigida a causa, o worker publica o acumulado sozinho; acompanhe o painel "Outbox: eventos
pendentes" voltar a zero. A entrega é at-least-once: o consumidor deduplica pelo atributo `event_id`.
