# SolidaryTechDLQComMensagens

Há mensagens na fila de mensagens mortas (DLQ) dos eventos de doação: algum consumidor tentou
processar o evento 5 vezes e desistiu.

## Diagnóstico

```bash
aws sqs receive-message --queue-url <url-da-dlq> --max-number-of-messages 5 \
  --message-attribute-names All --attribute-names All
```

O atributo `traceparent` da mensagem leva ao trace da doação original no Tempo e no New Relic.

## Correção

Corrigido o consumidor, devolva as mensagens para a fila principal com o redrive do SQS:

```bash
aws sqs start-message-move-task --source-arn <arn-da-dlq>
```
