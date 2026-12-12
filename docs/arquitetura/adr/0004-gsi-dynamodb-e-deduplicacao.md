# ADR 0004 - Índice secundário no DynamoDB e deduplicação de voluntários

Status: aceita
Data: 12/12/2026

## Contexto

A listagem de voluntários de uma ONG usava `Scan` com filtro, que lê a tabela inteira a cada chamada.
O custo de leitura e a latência cresciam com o número total de voluntários, e não com o tamanho da
resposta. Além disso, o mesmo e-mail podia ser inscrito várias vezes na mesma ONG, e um `ngo_id` inválido
causava erro 500.

## Decisão

- Criar o índice secundário global `ngo_id-index` (partition key `ngo_id`, projeção completa) e trocar o
  `Scan` por `Query`. A paginação usa o `LastEvaluatedKey`, devolvido ao cliente como um token em base64.
- Gerar o `volunteer_id` como UUIDv5 a partir de `ngo_id` e e-mail e gravar com
  `ConditionExpression="attribute_not_exists(volunteer_id)"`. Uma inscrição repetida retorna 409, sem
  precisar de tabela auxiliar e sem condição de corrida.
- Validar o `ngo_id` e responder 400 quando ele for inválido.

## Consequências

A leitura passa a custar o proporcional ao que é retornado, o que combina com o modo `PAY_PER_REQUEST`
da tabela.

Por outro lado:

- o índice dobra o custo de escrita, porque cada item é replicado nele. Isso é aceitável porque se
  escreve bem menos do que se lê;
- o `volunteer_id` passa a ser derivado do e-mail. Como ele já é devolvido pela API e não é segredo,
  consideramos o risco baixo. Se for preciso, dá para voltar a um UUID aleatório com um item separado
  para garantir a unicidade;
- o índice precisa existir no Terraform e no ambiente local.
