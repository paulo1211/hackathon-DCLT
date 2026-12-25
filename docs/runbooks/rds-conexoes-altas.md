# SolidaryTechRDSConexoesAltas

O RDS passou de 70 conexões por 10 minutos. O `db.t4g.micro` aceita cerca de 80.

## Diagnóstico

Cada réplica abre até `DB_MAX_OPEN_CONNS` (donation-service, padrão 10) ou
`GUNICORN_WORKERS x DB_POOL_MAX` (ngo-service) conexões. Com o HPA escalando, a soma passa do limite.

## Correção

- Reduza o pool por réplica ou o `maxReplicas` do HPA.
- Para crescer de verdade, troque a classe da instância no Terraform (`rds_instance_class`) ou
  coloque o RDS Proxy na frente do banco.
