# ADR 0003 - Idempotência das doações com Idempotency-Key

Status: aceita
Data: 12/12/2026

## Contexto

Em picos de acesso é comum o cliente ou o balanceador repetirem uma requisição, seja por timeout, retry
automático ou clique duplo. No código original, cada repetição do `POST /donations` criava uma doação
nova. Com um gateway de pagamento real, isso seria cobrar o doador duas vezes.

## Decisão

O POST passa a aceitar o header opcional `Idempotency-Key`, no mesmo modelo usado por APIs de pagamento:

- a chave é gravada em `donations.idempotency_key`, que tem um índice único parcial;
- a inserção usa `ON CONFLICT (idempotency_key) DO NOTHING`, o que funciona mesmo com requisições
  simultâneas, sem lock na aplicação;
- se a chave já existe e o payload é o mesmo, a API devolve 200 com a doação original, sem gerar novo
  evento;
- se a chave já existe com outro payload, a resposta é 409.

## Consequências

O cliente e o ingress podem fazer retry sem risco de duplicar doação. Isso foi testado com dez
requisições simultâneas usando a mesma chave: o resultado foi uma doação e um evento.

Requisições sem a chave continuam se comportando como antes, para não quebrar clientes existentes. O
front-end precisa passar a enviá-la sempre.
