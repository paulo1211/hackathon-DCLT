# ADR 0005 - Não provisionar ElastiCache

Status: aceita
Data: 12/12/2026

## Contexto

O README do repositório base lista o Amazon ElastiCache entre os recursos a provisionar, mas nenhum dos
três serviços usa Redis ou Memcached. O enunciado do Hackathon pede cluster, bancos de dados, mensageria
e rede, sem exigir cache.

## Decisão

Não provisionar o ElastiCache. Se surgir necessidade de cache (por exemplo, a listagem de ONGs ficar
muito acessada), a primeira opção é cache HTTP no ingress ou em CDN. Um módulo Terraform de ElastiCache
pode ser incluído depois, se fizer sentido.

## Consequências

Economia estimada entre 12 e 25 dólares por mês, considerando o menor nó com uma réplica, num projeto em
que o orçamento é curto. Também é um componente a menos para proteger, fazer backup e incluir no plano
de recuperação de desastre.

O projeto diverge do README base nesse ponto, e a justificativa é este registro.
