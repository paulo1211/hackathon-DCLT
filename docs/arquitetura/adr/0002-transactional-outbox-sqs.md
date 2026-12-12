# ADR 0002 - Transactional outbox para publicar eventos no SQS

Status: aceita
Data: 12/12/2026

## Contexto

No código original, a doação era gravada no PostgreSQL e o evento era enviado ao SQS numa goroutine
separada, sem retry (`go a.sendNotificationEvent(d)`). Se o SQS estivesse fora, se a rede desse timeout
ou se o pod fosse encerrado logo depois do commit, o evento se perdia e só ficava uma linha no log. Num
cenário de desastre não haveria como saber quais eventos faltaram.

## Decisão

Usar o padrão transactional outbox:

1. A doação e o evento são gravados na mesma transação; o evento vai para a tabela `donation_outbox`.
2. Um worker, que roda como goroutine dentro do próprio donation-service, reserva lotes de eventos
   pendentes com `FOR UPDATE SKIP LOCKED` e um lease de 30 segundos, publica no SQS e marca
   `published_at`.
3. Se a publicação falhar, `attempts` é incrementado e o evento é reagendado com backoff exponencial
   (1 s, 2 s, 4 s, até o limite de 5 minutos). Nenhum evento é descartado.
4. O corpo da mensagem continua sendo o JSON da doação, como no código original. `event_id`,
   `event_type` e `donation_id` vão como atributos da mensagem.

Alternativas consideradas:

- **Enviar ao SQS antes de responder ao cliente:** deixaria a API dependente do SQS, e as doações
  parariam junto com a fila.
- **Retry em memória:** perde os eventos se o pod reiniciar.
- **CDC com Debezium:** resolve o problema, mas é pesado demais para o tamanho do projeto e para o
  orçamento.

## Consequências

As doações continuam sendo aceitas com o SQS fora, e a perda de eventos fica limitada à perda do próprio
banco, que é coberta pelo backup do RDS. Mais de uma réplica pode processar o outbox ao mesmo tempo.

Em contrapartida:

- a entrega passa a ser at-least-once, e quem consome a fila precisa ignorar repetições usando o
  `event_id`;
- a publicação ganha um atraso de até `OUTBOX_POLL_INTERVAL` (1 segundo por padrão);
- a tabela de outbox cresce com o tempo e vai precisar de uma rotina de limpeza dos eventos já
  publicados.
