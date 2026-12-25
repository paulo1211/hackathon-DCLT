# SolidaryTechLatenciaAlta

O p95 da latência de um serviço passou de 500 ms por 5 minutos. Ainda não há erro, mas os doadores
já sentem a lentidão.

## Diagnóstico

1. Dashboard: compare "Latência p95" com "Requisições por segundo". Subiu junto com a carga?
2. Painéis de CPU, memória e HPA: os pods estão no limite? O HPA está no máximo?
3. Tempo: busque os traces mais lentos do serviço (`{resource.service.name="donation-service"} && duration > 500ms`)
   e veja qual span domina o tempo.
4. donation-service: o painel "Pool de conexões" mostra espera por conexão quando o pool esgota.

## Correção

- Carga legítima: aumente `maxReplicas` do HPA no overlay de produção.
- Banco lento: veja o painel do RDS (CPU e conexões) e as queries no trace.
- Pool esgotado: ajuste `DB_MAX_OPEN_CONNS` (Go) ou `DB_POOL_MAX` (Python) respeitando o limite de
  conexões do RDS.
