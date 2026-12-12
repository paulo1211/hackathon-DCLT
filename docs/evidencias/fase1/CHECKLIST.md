# Fase 1 - conferência manual

O `make verify-fase1` cobre o comportamento dos serviços. Os itens abaixo precisam de alguém olhando.

## Antes de tudo

- [ ] `make verify-fase1` terminou sem falhas (ver `ULTIMO.md`)

## Documentação

- [ ] Os diagramas de `docs/arquitetura/README.md` aparecem renderizados no GitHub e batem com o código
- [ ] O grupo concorda com as ADRs, principalmente a 0005 (sem ElastiCache) e a 0006 (conta AWS e modo Academy)
- [ ] Alguém de fora do grupo consegue rodar o projeto só com o README
- [ ] A tabela de andamento do README está atualizada

## Mudanças de contrato em relação ao código base

- [ ] Datas do ngo-service em ISO 8601 (antes vinham no formato HTTP, `Sat, 12 Dec ...`)
- [ ] Listagens continuam devolvendo uma lista; o cursor da próxima página vai em header
      (`X-Next-Before-Id` e `X-Next-Page-Token`)
- [ ] `volunteer_id` passou a ser derivado de `ngo_id` + e-mail, para evitar inscrição duplicada
- [ ] Novo endpoint `GET /ngos/{id}`

## Capturas para o relatório e o vídeo

- [ ] Terminal com o resultado do `make verify-fase1`
- [ ] Diagrama de contêineres e diagrama de sequência renderizados
- [ ] Trecho do relatório que mostra o teste com o SQS fora do ar
