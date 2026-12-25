# SolidaryTechHPANoMaximo

O HPA de um serviço está no máximo de réplicas há 10 minutos.

## Diagnóstico

1. Dashboard: "Réplicas do HPA" e "Requisições por segundo". A carga é real ou é um ataque?
2. `kubectl -n solidarytech describe hpa <serviço>`: métrica atual de CPU contra o alvo.
3. Os nós têm espaço para mais pods? `kubectl top nodes`.

## Correção

- Carga legítima: aumente `maxReplicas` no overlay de produção e, se preciso, o tamanho máximo do
  node group no Terraform.
- Tráfego anômalo: avalie limitar na borda (WAF no ALB).
